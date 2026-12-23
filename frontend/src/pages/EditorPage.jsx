import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import { ArrowLeft, Bold, Italic, Underline as UnderlineIcon, Heading1, Heading2, List, ListOrdered, Share2, Check, LoaderCircle, AlertCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import ShareDialog from "../components/ShareDialog";
import api, { getErrorMessage } from "../services/api";

function ToolButton({ label, active, onClick, children, disabled }) {
  return <button type="button" aria-label={label} title={label} disabled={disabled} onClick={onClick} className={`icon-button h-9 w-9 ${active ? "bg-indigo-50 text-brand" : ""}`} aria-pressed={active}>{children}</button>;
}

export default function EditorPage() {
  const { documentId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [document, setDocument] = useState(null);
  const [title, setTitle] = useState("");
  const [permission, setPermission] = useState("viewer");
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [shareOpen, setShareOpen] = useState(false);
  const [titleBusy, setTitleBusy] = useState(false);
  const saveTimer = useRef(null);
  const latestContent = useRef(null);
  const latestTitle = useRef("");
  const saveInFlight = useRef(false);
  const pendingSave = useRef(false);
  const saveContentRef = useRef(null);
  const lastSavedContent = useRef(null);

  const editor = useEditor({
    extensions: [StarterKit, Underline],
    content: { type: "doc", content: [{ type: "paragraph" }] },
    editable: false,
    editorProps: { attributes: { class: "tiptap min-h-[65vh] outline-none" } },
    onUpdate: ({ editor: currentEditor }) => {
      latestContent.current = currentEditor.getJSON();
      setStatus("editing");
      clearTimeout(saveTimer.current);
      saveTimer.current = setTimeout(() => saveContentRef.current?.(), 800);
    },
  });

  const saveContent = useCallback(async () => {
    if (!latestContent.current) return;
    if (saveInFlight.current) {
      pendingSave.current = true;
      return;
    }
    saveInFlight.current = true;
    setStatus("saving");
    setError("");
    const contentToSave = latestContent.current;
    try {
      await api.patch(`/documents/${documentId}`, { content: contentToSave });
      lastSavedContent.current = contentToSave;
      if (latestContent.current === contentToSave) setStatus("saved");
      else pendingSave.current = true;
    } catch (requestError) {
      setStatus("failed");
      setError(getErrorMessage(requestError, "Your changes could not be saved. Please try again."));
    } finally {
      saveInFlight.current = false;
      if (pendingSave.current) {
        pendingSave.current = false;
        saveTimer.current = setTimeout(() => saveContent(), 0);
      }
    }
  }, [documentId]);
  saveContentRef.current = saveContent;

  useEffect(() => {
    let active = true;
    setDocument(null);
    setStatus("loading");
    setError("");
    api.get(`/documents/${documentId}`)
      .then(({ data }) => {
        if (!active) return;
        setDocument(data);
        setTitle(data.title);
        latestTitle.current = data.title;
        setPermission(data.permission);
        latestContent.current = data.content;
        lastSavedContent.current = data.content;
        editor?.commands.setContent(data.content);
        editor?.setEditable(data.permission !== "viewer");
        setStatus("saved");
      })
      .catch((requestError) => {
        if (!active) return;
        setError(getErrorMessage(requestError, "Could not open this document."));
        setStatus("failed");
      });
    return () => { active = false; };
  }, [documentId, editor]);

  useEffect(() => {
    if (!editor || !document) return;
    editor.commands.setContent(document.content);
    editor.setEditable(permission !== "viewer");
  }, [editor, document?.id, permission]);

  useEffect(() => () => {
    clearTimeout(saveTimer.current);
    if (latestContent.current && latestContent.current !== lastSavedContent.current) {
      saveContentRef.current?.();
    }
  }, []);

  const saveTitle = async () => {
    const trimmed = title.trim();
    if (!trimmed) {
      setTitle(latestTitle.current);
      return;
    }
    if (trimmed === latestTitle.current || permission !== "owner") return;
    setTitleBusy(true);
    setError("");
    try {
      await api.patch(`/documents/${documentId}`, { title: trimmed });
      latestTitle.current = trimmed;
      setTitle(trimmed);
    } catch (requestError) {
      setTitle(latestTitle.current);
      setError(getErrorMessage(requestError, "Could not rename this document."));
    } finally {
      setTitleBusy(false);
    }
  };

  if (status === "loading" && !document) {
    return <div className="grid min-h-screen place-items-center text-sm text-muted"><LoaderCircle className="mr-2 animate-spin" size={17} /> Opening document…</div>;
  }
  if (!document) {
    return <div className="grid min-h-screen place-items-center p-6 text-center"><div><p className="text-sm text-red-700">{error || "Document is unavailable."}</p><Link to="/" className="mt-4 inline-block text-sm font-medium text-brand">Back to dashboard</Link></div></div>;
  }

  const statusLabel = { editing: "Editing…", saving: "Saving…", saved: "Saved", failed: "Save failed", loading: "Loading…" }[status];
  return (
    <div className="min-h-screen bg-white">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white">
        <div className="flex min-h-[66px] flex-wrap items-center justify-between gap-3 px-4 sm:px-7">
          <div className="flex min-w-0 items-center gap-3">
            <button onClick={() => navigate("/")} className="icon-button" aria-label="Back to dashboard"><ArrowLeft size={18} /></button>
            <div className="min-w-0">
              <input aria-label="Document title" value={title} readOnly={permission !== "owner"} disabled={titleBusy} onChange={(event) => setTitle(event.target.value)} onBlur={saveTitle} onKeyDown={(event) => event.key === "Enter" && event.currentTarget.blur()} className="w-full max-w-[48vw] truncate border-0 bg-transparent p-0 text-sm font-semibold text-ink outline-none focus:ring-0 focus-visible:rounded-sm focus-visible:ring-2 focus-visible:ring-indigo-200 sm:max-w-sm" />
              <span className="flex items-center gap-1 text-[11px] text-muted">{status === "saving" ? <LoaderCircle size={11} className="animate-spin" /> : status === "failed" ? <AlertCircle size={11} className="text-red-500" /> : <Check size={11} className="text-emerald-600" />}{statusLabel}{permission !== "owner" && <span className="ml-1 capitalize">· {permission} access</span>}</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {permission === "owner" && <button onClick={() => setShareOpen(true)} className="button-primary !px-3 !py-2"><Share2 size={15} /> <span className="hidden sm:inline">Share</span></button>}
          </div>
        </div>
        <div className="flex items-center gap-1 overflow-x-auto border-t border-slate-100 px-4 py-2 sm:px-7">
          <ToolButton label="Bold" disabled={permission === "viewer"} active={editor?.isActive("bold")} onClick={() => editor?.chain().focus().toggleBold().run()}><Bold size={16} /></ToolButton>
          <ToolButton label="Italic" disabled={permission === "viewer"} active={editor?.isActive("italic")} onClick={() => editor?.chain().focus().toggleItalic().run()}><Italic size={16} /></ToolButton>
          <ToolButton label="Underline" disabled={permission === "viewer"} active={editor?.isActive("underline")} onClick={() => editor?.chain().focus().toggleUnderline().run()}><UnderlineIcon size={16} /></ToolButton>
          <span className="mx-1 h-5 w-px bg-slate-200" />
          <ToolButton label="Heading 1" disabled={permission === "viewer"} active={editor?.isActive("heading", { level: 1 })} onClick={() => editor?.chain().focus().toggleHeading({ level: 1 }).run()}><Heading1 size={17} /></ToolButton>
          <ToolButton label="Heading 2" disabled={permission === "viewer"} active={editor?.isActive("heading", { level: 2 })} onClick={() => editor?.chain().focus().toggleHeading({ level: 2 }).run()}><Heading2 size={17} /></ToolButton>
          <span className="mx-1 h-5 w-px bg-slate-200" />
          <ToolButton label="Bulleted list" disabled={permission === "viewer"} active={editor?.isActive("bulletList")} onClick={() => editor?.chain().focus().toggleBulletList().run()}><List size={17} /></ToolButton>
          <ToolButton label="Numbered list" disabled={permission === "viewer"} active={editor?.isActive("orderedList")} onClick={() => editor?.chain().focus().toggleOrderedList().run()}><ListOrdered size={17} /></ToolButton>
          <span className="ml-auto text-xs text-muted">{permission === "viewer" ? "Read-only document" : "Changes save automatically"}</span>
        </div>
      </header>
      {error && <div role="alert" className="mx-auto mt-4 max-w-3xl rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
      <main className="mx-auto max-w-3xl px-6 py-10 sm:px-10 sm:py-14">
        <EditorContent editor={editor} />
      </main>
      {shareOpen && <ShareDialog documentId={documentId} onClose={() => setShareOpen(false)} />}
    </div>
  );
}
