from __future__ import annotations

from enum import Enum


class AdmissionManagementDecisionValue(str, Enum):
    """The authorized management-decision vocabulary — **ADR-033 §19.5**
    (Amendment A1), the ``admission_management_decisions`` row:

        ``decision`` (open_group / delay / reject / merge / open_multiple /
        split) ... **Recording a decision executes nothing**

    Six values, quoted from that line and repeated verbatim by the master
    plan's ACT-21 objective ("open group, delay, reject, merge demand, open
    multiple, split"). They are the decision a human took *about* demand —
    NOT the recommendation labels ``urgent`` / ``insufficient`` /
    ``growth_trend``, which belong to the ACT-20 read model and describe
    demand rather than answer it. ``open_group`` and ``merge`` appear in both
    vocabularies because a decision may agree with a recommendation by name;
    the remaining four decision values are authorized by the §19.5 table row
    itself.

    Every member is inert. ``OPEN_GROUP`` does not open a group,
    ``OPEN_MULTIPLE`` does not open several, ``SPLIT`` divides nothing and
    ``MERGE`` joins nothing: §19.5 and §19.9 both rule that recording a
    decision executes nothing, so these are the *names of what was decided*,
    stored for the record and read back by a human. Execution — creating a
    group, enrolling an applicant — remains a separate, deliberate command in
    its own domain.

    ``DELAY`` and ``REJECT`` are decisions about a demand group, not about a
    request's lifecycle. They neither imply nor perform the DEFERRED or
    DECLINED transition, which stay reachable only through the §19.4 matrix
    via their own commands. §19.6 keeps ``defer``/``decline`` as the state
    verbs and leaves these two as decision labels; nothing here is an
    auto-expiry, escalation, reminder or work item.
    """

    OPEN_GROUP = "open_group"
    DELAY = "delay"
    REJECT = "reject"
    MERGE = "merge"
    OPEN_MULTIPLE = "open_multiple"
    SPLIT = "split"
