import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { ArrowRight, LoaderCircle, LockKeyhole, Mail, UserRound, UsersRound } from "lucide-react";
import Brand from "../components/Brand";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [demoLoading, setDemoLoading] = useState(null);

  if (user) return <Navigate to="/" replace />;

  const selectDemoAccount = async (role) => {
    setDemoLoading(role);
    setError("");
    try {
      const { data } = await api.post("/auth/demo-ticket", { role });
      setEmail(role === "owner" ? "bilna@example.com" : "anjali@example.com");
      setPassword(data.ticket);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not prepare demo sign-in."));
    } finally {
      setDemoLoading(null);
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(email, password);
      navigate("/");
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Unable to log in."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="grid min-h-screen bg-white lg:grid-cols-[1.05fr_.95fr]">
      <section className="flex flex-col px-6 py-7 sm:px-12 lg:px-20">
        <Brand />
        <div className="mx-auto my-auto w-full max-w-md py-14">
          <div className="mb-8">
            <p className="mb-2 text-sm font-medium text-brand">Welcome back</p>
            <h1 className="text-3xl font-semibold tracking-tight text-ink">Sign in to your workspace</h1>
            <p className="mt-2 text-sm leading-6 text-muted">Your ideas, notes and team documents — all in one place.</p>
          </div>
          <form onSubmit={submit} className="space-y-4">
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-slate-700">Email address</span>
              <span className="relative block"><Mail className="absolute left-3 top-3 text-slate-400" size={17} /><input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" className="field w-full pl-10" /></span>
            </label>
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-slate-700">Password</span>
              <span className="relative block"><LockKeyhole className="absolute left-3 top-3 text-slate-400" size={17} /><input required type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" className="field w-full pl-10" /></span>
            </label>
            {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
            <button disabled={busy || demoLoading !== null} className="button-primary mt-2 w-full justify-center py-3">{busy ? "Signing in…" : "Sign in"} {!busy && <ArrowRight size={17} />}</button>
          </form>
          <div className="mt-7 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <p className="text-sm font-semibold text-ink">Explore CollabDocs using our demo accounts.</p>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <button
                type="button"
                disabled={busy || demoLoading !== null}
                onClick={() => selectDemoAccount("owner")}
                className="group flex min-h-16 items-center gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 px-3 py-3 text-left transition hover:border-indigo-300 hover:bg-indigo-50 disabled:cursor-wait disabled:opacity-60"
              >
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-white text-brand shadow-sm">
                  {demoLoading === "owner" ? <LoaderCircle className="animate-spin" size={18} /> : <UserRound size={18} />}
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-ink">Try as Demo Owner</span>
                  <span className="mt-0.5 block text-xs text-muted">Create, edit and share</span>
                </span>
              </button>
              <button
                type="button"
                disabled={busy || demoLoading !== null}
                onClick={() => selectDemoAccount("collaborator")}
                className="group flex min-h-16 items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 px-3 py-3 text-left transition hover:border-emerald-300 hover:bg-emerald-50 disabled:cursor-wait disabled:opacity-60"
              >
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-white text-emerald-700 shadow-sm">
                  {demoLoading === "collaborator" ? <LoaderCircle className="animate-spin" size={18} /> : <UsersRound size={18} />}
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-ink">Try as Demo Collaborator</span>
                  <span className="mt-0.5 block text-xs text-muted">Explore shared documents</span>
                </span>
              </button>
            </div>
          </div>
        </div>
        <p className="text-xs text-slate-400">© 2026 CollabDocs</p>
      </section>
      <aside className="hidden items-center justify-center bg-[#f3f5ff] p-12 lg:flex">
        <div className="max-w-md">
          <div className="rounded-2xl border border-white bg-white p-8 shadow-xl shadow-indigo-100/70">
            <div className="mb-8 flex items-center justify-between"><div className="h-2 w-24 rounded bg-indigo-100" /><div className="h-8 w-8 rounded-full bg-indigo-50" /></div>
            <div className="h-5 w-3/5 rounded bg-slate-100" />
            <div className="mt-6 space-y-3"><div className="h-3 rounded bg-slate-100" /><div className="h-3 w-11/12 rounded bg-slate-100" /><div className="h-3 w-4/5 rounded bg-slate-100" /></div>
            <div className="mt-8 rounded-xl bg-indigo-50 p-5"><div className="h-3 w-2/5 rounded bg-indigo-100" /><div className="mt-3 h-3 w-4/5 rounded bg-indigo-100/70" /></div>
            <div className="mt-6 flex items-center gap-3"><div className="h-8 w-8 rounded-full bg-amber-100" /><div className="h-3 w-24 rounded bg-slate-100" /></div>
          </div>
          <h2 className="mt-9 text-2xl font-semibold text-ink">Make space for good ideas.</h2>
          <p className="mt-2 text-sm leading-6 text-muted">Write clearly, keep everything organized, and bring your team along when you’re ready.</p>
        </div>
      </aside>
    </main>
  );
}
