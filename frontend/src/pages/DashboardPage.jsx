import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Plus, Upload, FileText, Clock3, LogOut, FolderOpen, Users, LoaderCircle, ArrowUpRight, Trash2 } from "lucide-react";
import Brand from "../components/Brand";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value));
}

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const uploadRef = useRef(null);
  const [view, setView] = useState("owned");
  const [documents, setDocuments] = useState([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState("");

  const loadDocuments = async (selectedView = view) => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get(selectedView === "shared" ? "/documents/shared" : "/documents");
      setDocuments(data);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not load documents."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadDocuments(view); }, [view]);

  const visibleDocuments = useMemo(
    () => documents.filter((document) => document.title.toLowerCase().includes(query.toLowerCase())),
    [documents, query],
  );

  const createDocument = async () => {
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/documents", {});
      navigate(`/documents/${data.id}`);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not create document."));
    } finally {
      setBusy(false);
    }
  };

  const uploadFile = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const extension = file.name.split(".").pop()?.toLowerCase();
    if (!["txt", "md", "docx", "pdf"].includes(extension)) {
      setError("Choose a .txt, .md, .docx, or .pdf file.");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setError("Files must be 2 MB or smaller.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post("/documents/upload", formData);
      navigate(`/documents/${data.id}`);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not import that file."));
    } finally {
      setBusy(false);
    }
  };

  const deleteDocument = async (event, document) => {
    event.stopPropagation();
    if (!window.confirm(`Delete "${document.title}"? This cannot be undone.`)) return;
    setDeletingId(document.id);
    setError("");
    try {
      await api.delete(`/documents/${document.id}`);
      setDocuments((current) => current.filter((item) => item.id !== document.id));
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not delete this document."));
    } finally {
      setDeletingId(null);
    }
  };

  const changeView = (nextView) => {
    setView(nextView);
    setQuery("");
  };

  return (
    <div className="min-h-screen bg-canvas">
      <aside className="fixed inset-y-0 left-0 hidden w-64 flex-col border-r border-slate-200 bg-white px-5 py-6 md:flex">
        <Brand />
        <div className="mt-10">
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Workspace</p>
          <nav className="mt-3 space-y-1">
            <button onClick={() => changeView("owned")} className={`nav-link ${view === "owned" ? "nav-link-active" : ""}`}><FolderOpen size={17} /> My documents</button>
            <button onClick={() => changeView("shared")} className={`nav-link ${view === "shared" ? "nav-link-active" : ""}`}><Users size={17} /> Shared with me</button>
          </nav>
        </div>
        <div className="mt-auto border-t border-slate-100 pt-4">
          <div className="flex items-center gap-3 px-2">
            <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-indigo-100 text-sm font-semibold text-brand">{user?.name?.slice(0, 1)}</div>
            <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium text-ink">{user?.name}</p><p className="truncate text-xs text-muted">{user?.email}</p></div>
            <button className="icon-button" aria-label="Log out" onClick={() => { logout(); navigate("/login"); }}><LogOut size={17} /></button>
          </div>
        </div>
      </aside>
      <main className="md:pl-64">
        <header className="sticky top-0 z-10 flex h-[68px] items-center justify-between border-b border-slate-200 bg-white/90 px-5 backdrop-blur sm:px-8">
          <div className="md:hidden"><Brand compact /></div>
          <div className="hidden text-sm text-muted md:block">Workspace <span className="px-2 text-slate-300">/</span><span className="font-medium text-ink">{view === "owned" ? "My documents" : "Shared with me"}</span></div>
          <div className="flex items-center gap-3 md:hidden">
            <button className={`icon-button ${view === "owned" ? "text-brand" : ""}`} aria-label="My documents" onClick={() => changeView("owned")}><FolderOpen size={18} /></button>
            <button className={`icon-button ${view === "shared" ? "text-brand" : ""}`} aria-label="Shared with me" onClick={() => changeView("shared")}><Users size={18} /></button>
            <button className="icon-button" aria-label="Log out" onClick={() => { logout(); navigate("/login"); }}><LogOut size={17} /></button>
          </div>
          <span className="hidden text-sm text-muted sm:inline">{user?.name ? `Good to see you, ${user.name}` : ""}</span>
        </header>
        <section className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-11">
          <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
            <div><p className="text-sm font-medium text-brand">{view === "owned" ? "YOUR LIBRARY" : "COLLABORATION"}</p><h1 className="mt-2 text-3xl font-semibold tracking-tight text-ink">{view === "owned" ? "My documents" : "Shared with me"}</h1><p className="mt-2 text-sm text-muted">{view === "owned" ? "A home for everything you’re working on." : "Documents teammates have shared with you."}</p></div>
            {view === "owned" && <div className="flex gap-2">
              <input ref={uploadRef} type="file" accept=".txt,.md,.docx,.pdf" className="hidden" onChange={uploadFile} />
              <button onClick={() => uploadRef.current?.click()} disabled={busy} className="button-secondary"><Upload size={16} /> <span className="hidden sm:inline">Upload file</span></button>
              <button onClick={createDocument} disabled={busy} className="button-primary">{busy ? <LoaderCircle className="animate-spin" size={16} /> : <Plus size={17} />} New document</button>
            </div>}
          </div>
          {error && <p role="alert" className="mt-5 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <label className="relative block w-full sm:max-w-sm"><Search size={17} className="absolute left-3 top-3 text-slate-400" /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search documents…" className="field w-full pl-10" /></label>
            <p className="text-xs text-muted">{visibleDocuments.length} {visibleDocuments.length === 1 ? "document" : "documents"}</p>
          </div>
          <div className="mt-5 overflow-hidden rounded-2xl border border-slate-200 bg-white">
            <div className="hidden grid-cols-[minmax(0,1fr)_190px_150px] gap-4 border-b border-slate-100 bg-slate-50/70 px-6 py-3 text-[11px] font-semibold uppercase tracking-wide text-slate-400 sm:grid"><span>Name</span><span>Owner</span><span>Last modified</span></div>
            {loading ? <div className="grid min-h-48 place-items-center text-sm text-muted"><span className="flex items-center gap-2"><LoaderCircle className="animate-spin" size={17} /> Loading documents…</span></div> : visibleDocuments.length === 0 ? (
              <div className="grid min-h-64 place-items-center px-6 text-center"><div><div className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-indigo-50 text-brand"><FileText size={22} /></div><h2 className="mt-4 font-medium text-ink">{query ? "No matching documents" : view === "owned" ? "Your library is ready" : "Nothing shared yet"}</h2><p className="mt-1 text-sm text-muted">{query ? "Try another search." : view === "owned" ? "Create your first document or import a text file." : "When someone shares a document, it will appear here."}</p></div></div>
            ) : visibleDocuments.map((document) => (
              <div key={document.id} className="flex items-center border-b border-slate-100 transition hover:bg-slate-50">
                <button onClick={() => navigate(`/documents/${document.id}`)} className="grid min-w-0 flex-1 grid-cols-1 gap-2 px-5 py-4 text-left sm:grid-cols-[minmax(0,1fr)_190px_150px] sm:items-center sm:gap-4 sm:px-6">
                  <span className="flex min-w-0 items-center gap-3"><span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-indigo-50 text-brand"><FileText size={18} /></span><span className="min-w-0"><span className="block truncate text-sm font-medium text-ink">{document.title}</span><span className="mt-1 block text-xs capitalize text-muted">{view === "owned" ? "You own this" : `${document.permission} access`}</span></span></span>
                  <span className="flex items-center gap-2 pl-[52px] text-sm text-slate-600 sm:pl-0">{view === "owned" ? "You" : document.owner_name}</span>
                  <span className="flex items-center gap-1.5 pl-[52px] text-xs text-muted sm:pl-0"><Clock3 size={14} /> {formatDate(document.updated_at)} <ArrowUpRight size={14} className="ml-auto sm:hidden" /></span>
                </button>
                {view === "owned" && <button type="button" aria-label={`Delete ${document.title}`} title="Delete document" disabled={deletingId === document.id} onClick={(event) => deleteDocument(event, document)} className="icon-button mr-3 shrink-0 text-slate-400 hover:bg-red-50 hover:text-red-600 sm:mr-5">
                  {deletingId === document.id ? <LoaderCircle className="animate-spin" size={17} /> : <Trash2 size={17} />}
                </button>}
              </div>
            ))}
          </div>
          {view === "owned" && <p className="mt-4 text-xs text-muted">Supported imports: TXT, Markdown, Word (.docx), and PDF, up to 2 MB. Scanned PDFs are not supported.</p>}
          {busy && <div className="sr-only" aria-live="polite">Working…</div>}
        </section>
      </main>
    </div>
  );
}
