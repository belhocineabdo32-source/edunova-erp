from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProgramBase(BaseModel):
    code: str

    name: str

    description: str | None = None

    display_order: int = 1

    is_active: bool = True

    # ACT-23 (ADR-033 §20.6/§20.8): the program declares whether a placement
    # test is required. Defaulted false so an existing client that omits the
    # field creates exactly what it created before. Set/cleared with
    # ``programs.update``, read with ``programs.view`` — zero new permission
    # codes (§20.9). The flag gates nothing on its own; the gate on admission
    # approval is Admission's own guard and is ACT-25's (§20.7).
    requires_placement_test: bool = False

    # R-2.2: the authoritative Subject → Program reference (``subjects.id``).
    # Defaulted ``None`` so an existing client that omits the field creates
    # exactly what it created before, and so "not recorded" stays expressible.
    # Read with ``programs.view``, set/cleared with ``programs.update`` — no new
    # permission code, no new endpoint, no Subject payload nested here.
    subject_id: str | None = None


class ProgramCreate(ProgramBase):
    pass


class ProgramUpdate(BaseModel):
    code: str | None = None

    name: str | None = None

    description: str | None = None

    display_order: int | None = None

    is_active: bool | None = None

    # Optional-with-None like every other field here: the router forwards only
    # ``exclude_unset`` keys, so omitting it leaves the flag untouched and
    # sending ``false`` clears it.
    requires_placement_test: bool | None = None

    # R-2.2: same ``exclude_unset`` contract — omitting it leaves the reference
    # untouched, and sending ``null`` explicitly retracts an assignment.
    subject_id: str | None = None


class ProgramResponse(ProgramBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    school_id: str

    created_at: datetime

    updated_at: datetime
