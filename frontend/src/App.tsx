import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import AppShell from './components/AppShell'
import Login from './screens/Login'
import Dashboard from './screens/Dashboard'
import StudentsList from './screens/StudentsList'
import StudentDetail from './screens/StudentDetail'
import StudentForm from './screens/StudentForm'
import GroupsList from './screens/GroupsList'
import GroupDetail from './screens/GroupDetail'
import GroupForm from './screens/GroupForm'
import LessonsList from './screens/LessonsList'
import LessonView from './screens/LessonView'
import LessonForm from './screens/LessonForm'
import Attendance from './screens/Attendance'
import SessionForm from './screens/SessionForm'
import EnrollmentForm from './screens/EnrollmentForm'
import TeachersList from './screens/TeachersList'
import TeacherForm from './screens/TeacherForm'
import TeacherDetail from './screens/TeacherDetail'
import AcademicYearsList from './screens/AcademicYearsList'
import AcademicYearForm from './screens/AcademicYearForm'
import ClassesList from './screens/ClassesList'
import ClassForm from './screens/ClassForm'
import AdmissionsList from './screens/AdmissionsList'
import AdmissionForm from './screens/AdmissionForm'
import AdmissionDetail from './screens/AdmissionDetail'
import AssessmentsList from './screens/AssessmentsList'
import AssessmentForm from './screens/AssessmentForm'
import AssessmentDetail from './screens/AssessmentDetail'
import ContractsList from './screens/ContractsList'
import ContractForm from './screens/ContractForm'
import ContractDetail from './screens/ContractDetail'
import InvoicesList from './screens/InvoicesList'
import InvoiceDetail from './screens/InvoiceDetail'
import ProgramsList from './screens/ProgramsList'
import ProgramForm from './screens/ProgramForm'
import SubjectsList from './screens/SubjectsList'
import SubjectForm from './screens/SubjectForm'
import CurriculaList from './screens/CurriculaList'
import CurriculumForm from './screens/CurriculumForm'
import LevelsList from './screens/LevelsList'
import LevelForm from './screens/LevelForm'
import ScopesList from './screens/ScopesList'
import ScopeForm from './screens/ScopeForm'
import TemplatesList from './screens/TemplatesList'
import TemplateForm from './screens/TemplateForm'
import TemplateVersionsList from './screens/TemplateVersionsList'
import TemplateVersionForm from './screens/TemplateVersionForm'
import TemplatePreview from './screens/TemplatePreview'
import ConfigList from './screens/ConfigList'
import ConfigForm from './screens/ConfigForm'
import ConfigRunner from './screens/ConfigRunner'
import DocumentsList from './screens/DocumentsList'
import DocumentDetail from './screens/DocumentDetail'
import ReceiptsList from './screens/ReceiptsList'
import ReceiptDetail from './screens/ReceiptDetail'
import CertificatesList from './screens/CertificatesList'
import CertificateDetail from './screens/CertificateDetail'
import CertificateEligibility from './screens/CertificateEligibility'
import IdentityUsers from './screens/IdentityUsers'
import IdentityUserDetail from './screens/IdentityUserDetail'
import IdentityRoles from './screens/IdentityRoles'
import IdentityPermissions from './screens/IdentityPermissions'
import ReceptionToday from './screens/ReceptionToday'

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth()
  if (!isAuthenticated) return <Navigate to="/login" replace />
  return <>{children}</>
}

export default function App() {
  const { isAuthenticated } = useAuth()

  return (
    <Routes>
      <Route path="/login" element={isAuthenticated ? <Navigate to="/dashboard" replace /> : <Login />} />
      <Route
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/reception" element={<ReceptionToday />} />
        <Route path="/students" element={<StudentsList />} />
        <Route path="/students/new" element={<StudentForm />} />
        <Route path="/students/:studentId" element={<StudentDetail />} />
        <Route path="/students/:studentId/edit" element={<StudentForm />} />
        <Route path="/students/:studentId/enroll" element={<EnrollmentForm />} />
        <Route path="/groups" element={<GroupsList />} />
        <Route path="/groups/new" element={<GroupForm />} />
        <Route path="/groups/:groupId" element={<GroupDetail />} />
        <Route path="/groups/:groupId/edit" element={<GroupForm />} />
        <Route path="/lessons" element={<LessonsList />} />
        <Route path="/lessons/new" element={<LessonForm />} />
        <Route path="/lessons/:lessonId" element={<LessonView />} />
        <Route path="/attendance" element={<Attendance />} />
        <Route path="/attendance/sessions/new" element={<SessionForm />} />
        <Route path="/teachers" element={<TeachersList />} />
        <Route path="/teachers/new" element={<TeacherForm />} />
        <Route path="/teachers/:teacherId" element={<TeacherDetail />} />
        <Route path="/teachers/:teacherId/edit" element={<TeacherForm />} />
        <Route path="/academic-years" element={<AcademicYearsList />} />
        <Route path="/academic-years/new" element={<AcademicYearForm />} />
        <Route path="/academic-years/:yearId/edit" element={<AcademicYearForm />} />
        <Route path="/classes" element={<ClassesList />} />
        <Route path="/classes/new" element={<ClassForm />} />
        <Route path="/classes/:classId/edit" element={<ClassForm />} />
        <Route path="/admissions" element={<AdmissionsList />} />
        <Route path="/admissions/new" element={<AdmissionForm />} />
        <Route path="/admissions/:admissionId" element={<AdmissionDetail />} />
        <Route path="/assessments" element={<AssessmentsList />} />
        <Route path="/assessments/new" element={<AssessmentForm />} />
        <Route path="/assessments/:assessmentId" element={<AssessmentDetail />} />
        <Route path="/finance/contracts" element={<ContractsList />} />
        <Route path="/finance/contracts/new" element={<ContractForm />} />
        <Route path="/finance/contracts/:contractId" element={<ContractDetail />} />
        <Route path="/finance/invoices" element={<InvoicesList />} />
        <Route path="/finance/invoices/:invoiceId" element={<InvoiceDetail />} />
        {/* ADR-044 Phase 1 + UX completion — academic configuration chain */}
        <Route path="/subjects" element={<SubjectsList />} />
        <Route path="/subjects/new" element={<SubjectForm />} />
        <Route path="/subjects/:subjectId/edit" element={<SubjectForm />} />
        <Route path="/programs" element={<ProgramsList />} />
        <Route path="/programs/new" element={<ProgramForm />} />
        <Route path="/programs/:programId/edit" element={<ProgramForm />} />
        <Route path="/programs/:programId/curricula" element={<CurriculaList />} />
        <Route path="/programs/:programId/curricula/new" element={<CurriculumForm />} />
        <Route path="/curricula/:curriculumId/edit" element={<CurriculumForm />} />
        <Route path="/curricula/:curriculumId/levels" element={<LevelsList />} />
        <Route path="/curricula/:curriculumId/levels/new" element={<LevelForm />} />
        <Route path="/levels/:levelId/edit" element={<LevelForm />} />
        <Route path="/levels/:levelId/scopes" element={<ScopesList />} />
        <Route path="/levels/:levelId/scopes/new" element={<ScopeForm />} />
        <Route path="/scopes/:scopeId/edit" element={<ScopeForm />} />
        {/* ADR-045 T1 — generic Template Management + Preview */}
        <Route path="/templates" element={<TemplatesList />} />
        <Route path="/templates/new" element={<TemplateForm />} />
        <Route path="/templates/:templateId/edit" element={<TemplateForm />} />
        <Route path="/templates/:templateId" element={<TemplateVersionsList />} />
        <Route path="/templates/:templateId/versions/new" element={<TemplateVersionForm />} />
        <Route path="/templates/:templateId/versions/:number/edit" element={<TemplateVersionForm />} />
        <Route path="/templates/:templateId/versions/:number/preview" element={<TemplatePreview />} />
        {/* ADR-045 T2 — Reports + Operational Forms (distinct surfaces) */}
        <Route path="/reports" element={<ConfigList category="reports" />} />
        <Route path="/reports/new" element={<ConfigForm category="reports" />} />
        <Route path="/reports/:itemId/edit" element={<ConfigForm category="reports" />} />
        <Route path="/reports/:itemId/run" element={<ConfigRunner category="reports" />} />
        <Route path="/operational-forms" element={<ConfigList category="operational-forms" />} />
        <Route path="/operational-forms/new" element={<ConfigForm category="operational-forms" />} />
        <Route path="/operational-forms/:itemId/edit" element={<ConfigForm category="operational-forms" />} />
        <Route path="/operational-forms/:itemId/run" element={<ConfigRunner category="operational-forms" />} />
        {/* ADR-045 T3 — generic Official Documents foundation UI */}
        <Route path="/documents" element={<DocumentsList />} />
        <Route path="/documents/:documentId" element={<DocumentDetail />} />
        {/* ADR-045 T5 — Payment Receipts */}
        <Route path="/receipts" element={<ReceiptsList />} />
        <Route path="/receipts/:receiptId" element={<ReceiptDetail />} />
        <Route path="/certificates" element={<CertificatesList />} />
        <Route path="/certificates/eligibility" element={<CertificateEligibility />} />
        <Route path="/certificates/:certificateId" element={<CertificateDetail />} />
        {/* Identity administration (super_admin — gated by the existing
            system-role claim in AppShell nav; backend stays authoritative) */}
        <Route path="/identity/users" element={<IdentityUsers />} />
        <Route path="/identity/users/:userId" element={<IdentityUserDetail />} />
        <Route path="/identity/roles" element={<IdentityRoles />} />
        <Route path="/identity/permissions" element={<IdentityPermissions />} />
      </Route>
      <Route path="*" element={<Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />} />
    </Routes>
  )
}
