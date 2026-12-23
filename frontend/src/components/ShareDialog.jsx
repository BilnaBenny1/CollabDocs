import { useEffect, useState } from "react";
import { X, UserPlus, Trash2, Users } from "lucide-react";
import api, { getErrorMessage } from "../services/api";

export default function ShareDialog({ documentId, onClose }) {
  const [email, setEmail] = useState("");
  const [permission, setPermission] = useState("editor");
  const [collaborators, setCollaborators] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const loadCollaborators = async () => {
    try {
      const { data } = await api.get(`/documents/${documentId}/shares`);
      setCollaborators(data);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not load collaborators."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadCollaborators(); }, [documentId]);

  const share = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post(`/documents/${documentId}/shares`, { email, permission });
      setEmail("");
      await loadCollaborators();
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not share this document."));
    } finally {
      setBusy(false);
    }
  };

  const revoke = async (userId) => {
    setBusy(true);
    setError("");
    try {
      await api.delete(`/documents/${documentId}/shares/${userId}`);
      setCollaborators((current) => current.filter((person) => person.user_id !== userId));
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not remove access."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/35 p-4" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section role="dialog" aria-modal="true" aria-labelledby="share-title" className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl">
        <header className="mb-5 flex items-start justify-between">
          <div>
            <h2 id="share-title" className="text-lg font-semibold text-ink">Share document</h2>
            <p className="mt-1 text-sm text-muted">Invite a registered CollabDocs user.</p>
          </div>
          <button aria-label="Close sharing dialog" onClick={onClose} className="icon-button"><X size={18} /></button>
        </header>
        <form onSubmit={share} className="flex flex-col gap-3 sm:flex-row">
          <input required type="email" placeholder="name@example.com" value={email} onChange={(event) => setEmail(event.target.value)} className="field flex-1" />
          <select value={permission} onChange={(event) => setPermission(event.target.value)} className="field sm:w-32">
            <option value="editor">Editor</option>
            <option value="viewer">Viewer</option>
          </select>
          <button disabled={busy} className="button-primary"><UserPlus size={16} /> Share</button>
        </form>
        {error && <p role="alert" className="mt-3 text-sm text-red-600">{error}</p>}
        <div className="mt-6 border-t border-slate-100 pt-4">
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted">People with access</h3>
          {loading ? <p className="text-sm text-muted">Loading…</p> : collaborators.length === 0 ? (
            <div className="flex items-center gap-2 py-4 text-sm text-muted"><Users size={16} /> No collaborators yet.</div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {collaborators.map((person) => (
                <li key={person.user_id} className="flex items-center justify-between py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-ink">{person.name}</p>
                    <p className="truncate text-xs text-muted">{person.email}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs capitalize text-slate-600">{person.permission}</span>
                    <button aria-label={`Remove ${person.name}`} disabled={busy} onClick={() => revoke(person.user_id)} className="icon-button text-slate-400 hover:text-red-600"><Trash2 size={16} /></button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
