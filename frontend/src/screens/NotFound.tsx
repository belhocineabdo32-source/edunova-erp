import { Link, useLocation } from 'react-router-dom'
import { EmptyState } from '../components/ui'

// X-DP-02/06 (2026-12-04): an authenticated user who mistypes a URL sees an
// honest not-found screen inside the shell, not a silent redirect to the
// dashboard. A redirect would make a broken link look like it worked. An
// unauthenticated visitor is still sent to /login by the route guard.
export default function NotFound() {
  const { pathname } = useLocation()
  return (
    <div>
      <EmptyState
        title="Page not found"
        hint={`There is no page at ${pathname}. Check the address, or use the navigation to continue.`}
      />
      <p>
        <Link className="btn btn-primary" to="/dashboard">Back to dashboard</Link>
      </p>
    </div>
  )
}
