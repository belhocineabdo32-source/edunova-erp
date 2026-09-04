import { useNavigate } from 'react-router-dom'
import { Link } from 'react-router-dom'
import GuardianPicker from '../components/GuardianPicker'
import PageHeader from '../components/PageHeader'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// Admission V2 — the Guardian directory (ACT-26/ACT-27, ADR-037 §18).
//
// This screen gives the guardian relationship a front door of its own. Until
// now a guardian could only be reached *through* a student (the Student 360
// Guardians tab) or *while* registering one, which made the one fact §18.2
// ruling 2 establishes — that a guardian stands for one **or many** students —
// invisible unless you already knew which student to open.
//
// **It is a search screen, not a listing, and says so.** `GET /guardians`
// requires `q` (min_length=1): there is no "all guardians" read, no page count
// and no total. Rendering a paginated table here would imply an endpoint that
// does not exist, so the screen asks for a name or a phone instead — and the
// search itself is `GuardianPicker`, reused verbatim rather than reimplemented,
// which is what keeps §18.10 item 1's guarantees (no normalisation, no fuzzy
// match, no ranking, no duplicate warning, no merge) true here for free.
//
// Deliberately absent, and not to be added:
//   * **no delete** — §18.10 item 2 retains an unlinked guardian and leaves
//     guardian deletion undecided; there is no `DELETE /guardians/{id}` to call;
//   * **no merge / "possible duplicate" / match score** (§18.10 item 1);
//   * **no primary guardian, emergency contact or pickup badge**, and no
//     ranking sort (§18.10 item 4 leaves all three undecided);
//   * **nothing financial** — no payer, balance, family account or sibling
//     discount (§18.7): the guardian does not own Finance.
export default function GuardiansList() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const canSearch = user?.permissions?.includes('students.view') ?? false

  return (
    <div>
      {/* FRONTEND V2 §3/§24 PHASE 4 — the shared page header. The sentence that
          used to sit in a toolbar under the title is the subtitle now: it says
          what the screen is for, which on this one is also what it is not.
          No `actions`: a guardian is only ever created from the picker's own
          registration control, beside the search that would have found an
          existing one (§18.10 item 1). */}
      <PageHeader
        title="Guardians"
        subtitle="A guardian may stand for one student or several. Siblings are read from that relationship — there is no family record to maintain."
      />

      {canSearch ? (
        <>
          {/* Selecting a result opens the guardian rather than "using" it:
              the same search, a different destination. Registering also lands
              on the new guardian's page, which is where students get linked. */}
          <GuardianPicker
            selected={null}
            onSelect={(g) => {
              if (g) navigate(`/guardians/${g.id}`)
            }}
          />
          <p className="text-sm text-muted">
            Search by name or phone. There is no full guardian list to browse,
            and two records may legitimately share a name and a phone — nothing
            is matched, merged or de-duplicated automatically.
          </p>
          <p className="text-sm text-muted">
            Looking for a student instead? <Link to="/students">Students</Link>{' '}
            lists every student, and each one shows its guardians and siblings.
          </p>
        </>
      ) : (
        <div className="alert alert-info" role="note">
          {permissionDenied('students.view', { contact: true })}
        </div>
      )}
    </div>
  )
}
