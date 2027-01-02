import { Link, Navigate, Route, Routes } from "react-router";

import { useAuth } from "./auth";
import Audit from "./pages/Audit";
import DecisionDetail from "./pages/DecisionDetail";
import Decisions from "./pages/Decisions";
import Login from "./pages/Login";
import NewDecision from "./pages/NewDecision";
import Policies from "./pages/Policies";
import Reviews from "./pages/Reviews";
import Users from "./pages/Users";

export default function App() {
  const { user, loading, logout } = useAuth();

  if (loading) return <p className="p-6">Loading...</p>;
  if (!user) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  // These only hide links. The backend is what enforces permissions.
  const canSeeReviews = ["admin", "reviewer", "auditor"].includes(user.role);
  const canSeeAudit = ["admin", "auditor"].includes(user.role);

  return (
    <>
      <nav className="flex flex-wrap items-center gap-4 border-b bg-white px-6 py-3">
        <Link to="/" className="font-semibold">Decisions</Link>
        <Link to="/policies">Policies</Link>
        {canSeeReviews && <Link to="/reviews">Reviews</Link>}
        {canSeeAudit && <Link to="/users">Users</Link>}
        {canSeeAudit && <Link to="/audit">Audit</Link>}
        <span className="ml-auto text-sm text-slate-500">
          {user.full_name} ({user.role})
        </span>
        <button onClick={logout} className="text-sm text-indigo-700">Log out</button>
      </nav>
      <main className="mx-auto max-w-3xl space-y-4 p-6">
        <Routes>
          <Route path="/" element={<Decisions />} />
          <Route path="/decisions/new" element={<NewDecision />} />
          <Route path="/decisions/:id" element={<DecisionDetail />} />
          <Route path="/policies" element={<Policies />} />
          <Route path="/users" element={<Users />} />
          <Route path="/reviews" element={<Reviews />} />
          <Route path="/audit" element={<Audit />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}