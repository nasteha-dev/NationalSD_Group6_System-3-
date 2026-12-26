import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import Layout from './components/Layout'
import { Spinner } from './components/ui'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Schools from './pages/Schools'
import SchoolProfile from './pages/SchoolProfile'
import SchoolForm from './pages/SchoolForm'
import Approvals from './pages/Approvals'
import RequestDetail from './pages/RequestDetail'
import Reports from './pages/Reports'
import Assistant from './pages/Assistant'
import UsersPage from './pages/UsersPage'
import Settings from './pages/Settings'
import Buildings from './pages/Buildings'
import Enrollment from './pages/Enrollment'
import Facilities from './pages/Facilities'

function Guard({ perm, children }) {
  const { can } = useAuth()
  if (perm && !can(perm)) {
    return <div className="card p-10 text-center"><h2 className="font-display text-xl font-semibold text-ink">Access denied</h2>
      <p className="mt-1 text-sm text-slate-500">Your role does not have permission to open this page.</p></div>
  }
  return children
}

export default function App() {
  const { user, ready } = useAuth()
  if (!ready) return <Spinner />
  if (!user) return <Routes><Route path="*" element={<Login />} /></Routes>
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Guard perm="dashboard.view"><Dashboard /></Guard>} />
        <Route path="schools" element={<Guard perm="school.view"><Schools /></Guard>} />
        <Route path="schools/new" element={<Guard perm="school.propose"><SchoolForm /></Guard>} />
        <Route path="schools/:id" element={<Guard perm="school.view"><SchoolProfile /></Guard>} />
        <Route path="approvals" element={<Guard perm="school.view"><Approvals /></Guard>} />
        <Route path="approvals/:id" element={<Guard perm="school.view"><RequestDetail /></Guard>} />
        <Route path="approvals/:id/edit" element={<Guard perm="school.propose"><SchoolForm /></Guard>} />
        <Route path="reports" element={<Guard perm="report.view"><Reports /></Guard>} />
        <Route path="chatbot" element={<Guard perm="chatbot.use"><Assistant /></Guard>} />
        <Route path="assistant" element={<Navigate to="/chatbot" replace />} />
        <Route path="facilities" element={<Guard perm="school.view"><Facilities /></Guard>} />
        <Route path="buildings" element={<Guard perm="school.view"><Buildings /></Guard>} />
        <Route path="enrollment" element={<Guard perm="school.view"><Enrollment /></Guard>} />
        <Route path="users" element={<Guard perm="user.manage"><UsersPage /></Guard>} />
        <Route path="audit" element={<Navigate to="/users?tab=audit" replace />} />
        <Route path="settings" element={<Settings />} />
        <Route path="profile" element={<Navigate to="/settings" replace />} />
        <Route path="login" element={<Navigate to="/" replace />} />
        <Route path="*" element={<div className="card p-10 text-center text-slate-500">Page not found.</div>} />
      </Route>
    </Routes>
  )
}
