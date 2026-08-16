"""ADR-045 T1 — template domain tests (Template, TemplateVersion,
TemplateDefinition: lifecycle, immutability, validation)."""

from __future__ import annotations

import json

import pytest

from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.entities.template_version import (
    DRAFT,
    PUBLISHED,
    RETIRED,
    TemplateDefinition,
    TemplateVersion,
)
from app.domains.document_engine.exceptions import (
    InvalidBindingError,
    InvalidGenerationStateError,
)

NEUTRAL_SCHEMA = {"name": {"type": "str", "required": True}}
NEUTRAL_BODY = "<html><body><h1>Sample Document</h1><p>{{ data.name }}</p></body></html>"
NEUTRAL_LOCALES = {"en": {"direction": "ltr", "default": True}}


class TestTemplate:
    def test_create(self) -> None:
        t = Template.create(tenant_id="t", code="sample-doc", name="Sample")
        assert t.code == "sample-doc"
        assert t.is_active is True

    def test_code_validation(self) -> None:
        with pytest.raises(ValueError):
            Template.create(tenant_id="t", code="bad code!", name="X")

    def test_update_surface(self) -> None:
        t = Template.create(tenant_id="t", code="c", name="A")
        t.apply_update({"name": "B", "is_active": False})
        assert t.name == "B" and t.is_active is False
        with pytest.raises(ValueError):
            t.apply_update({"status": "X"})


class TestTemplateVersion:
    def test_create_draft(self) -> None:
        v = TemplateVersion.create(tenant_id="t", template_id="tp", number=1)
        assert v.status == DRAFT

    def test_publish_freezes_and_retire(self) -> None:
        v = TemplateVersion.create(tenant_id="t", template_id="tp", number=1)
        v.attach_definition("def-1")
        v.publish()
        assert v.status == PUBLISHED
        v.retire()
        assert v.status == RETIRED

    def test_publish_without_definition_rejected(self) -> None:
        v = TemplateVersion.create(tenant_id="t", template_id="tp", number=1)
        with pytest.raises(InvalidGenerationStateError):
            v.publish()

    def test_republish_rejected(self) -> None:
        v = TemplateVersion.create(tenant_id="t", template_id="tp", number=1)
        v.attach_definition("def-1")
        v.publish()
        with pytest.raises(InvalidGenerationStateError):
            v.publish()

    def test_retire_draft_rejected(self) -> None:
        v = TemplateVersion.create(tenant_id="t", template_id="tp", number=1)
        with pytest.raises(InvalidGenerationStateError):
            v.retire()

    def test_attach_definition_only_in_draft(self) -> None:
        v = TemplateVersion.create(tenant_id="t", template_id="tp", number=1)
        v.attach_definition("def-1")
        v.publish()
        with pytest.raises(InvalidGenerationStateError):
            v.attach_definition("def-2")


class TestTemplateDefinition:
    def _definition(self, **kw) -> TemplateDefinition:
        params = dict(
            tenant_id="t",
            version_id="v-1",
            body_html=NEUTRAL_BODY,
            allowed_schema=NEUTRAL_SCHEMA,
            bindings={},
            output_capabilities=["html", "print"],
            asset_refs=[],
            localization_variants=NEUTRAL_LOCALES,
        )
        params.update(kw)
        return TemplateDefinition.create(**params)

    def test_create_validates_and_serializes(self) -> None:
        d = self._definition()
        assert json.loads(d.allowed_schema)["name"]["type"] == "str"
        assert json.loads(d.localization_variants)["en"]["direction"] == "ltr"

    def test_binding_outside_schema_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            self._definition(bindings={"x": "name.unknown"})

    def test_binding_path_inside_schema_ok(self) -> None:
        d = self._definition(bindings={"who": "name"})
        assert json.loads(d.bindings)["who"] == "name"

    def test_unknown_output_capability_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            self._definition(output_capabilities=["html", "excel"])  # excel = T2

    def test_bad_asset_ref_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            self._definition(asset_refs=["../etc/passwd"])

    def test_bad_locale_direction_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            self._definition(localization_variants={"ar": {"direction": "up"}})

    def test_update_revalidates_merged_content(self) -> None:
        d = self._definition()
        d.apply_update(allowed_schema={"other": {"type": "str"}})
        assert set(json.loads(d.allowed_schema)) == {"other"}
        with pytest.raises(InvalidBindingError):
            d.apply_update(bindings={"who": "name"})  # 'name' no longer in schema

    def test_empty_body_rejected(self) -> None:
        with pytest.raises(InvalidBindingError):
            self._definition(body_html="   ")
