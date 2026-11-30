import { Link } from "react-router-dom";

export function UnauthorizedPage() {
  return (
    <div className="mx-auto max-w-lg px-4 py-16 text-center space-y-4">
      <h1 className="text-2xl font-bold text-navy-900">Access Restricted</h1>
      <p className="text-sm text-slate-600">
        Your active role does not have permission to open this page.
      </p>
      <Link
        to="/"
        className="inline-flex items-center rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
      >
        Return to MediCase Home
      </Link>
    </div>
  );
}
