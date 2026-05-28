import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Clock3,
  Copy,
  Database,
  FilePlus2,
  GitBranch,
  KeyRound,
  Layers3,
  Lock,
  LogOut,
  Network,
  Radio,
  RotateCcw,
  Send,
  ShieldCheck,
  Sparkles,
  Users,
  Zap,
} from "lucide-react";
import "./styles.css";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";
const WS_URL = import.meta.env.VITE_WS_URL ?? "ws://127.0.0.1:8000/ws";

const FEATURES = [
  { icon: Zap, label: "Live WebSocket sync" },
  { icon: BrainCircuit, label: "Conflict intelligence" },
  { icon: GitBranch, label: "Version restore" },
  { icon: Lock, label: "Secure sessions" },
];

const PIPELINE = [
  "User edit captured",
  "Base version checked",
  "Conflict reason generated",
  "All users receive update",
];

function App() {
  const [auth, setAuth] = useStoredAuth();
  const [mode, setMode] = useState("login");
  const [authForm, setAuthForm] = useState({ username: "", email: "", password: "" });
  const [authError, setAuthError] = useState("");
  const [documents, setDocuments] = useState([]);
  const [activeDoc, setActiveDoc] = useState(null);
  const [draft, setDraft] = useState("");
  const [versions, setVersions] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [activeUsers, setActiveUsers] = useState([]);
  const [activityLog, setActivityLog] = useState([]);
  const [status, setStatus] = useState("offline");
  const [shareCode, setShareCode] = useState("");
  const [lastSelection, setLastSelection] = useState({ start: 0, end: 0 });
  const socketRef = useRef(null);
  const textareaRef = useRef(null);

  const latestConflict = useMemo(() => conflicts[0], [conflicts]);
  const versionLabel = activeDoc ? `v${activeDoc.version}` : "v0";
  const wordCount = draft.trim() ? draft.trim().split(/\s+/).length : 0;
  const characterCount = draft.length;
  const activeUsersLabel = activeDoc ? `${activeUsers.length || 1} online` : "No room";

  useEffect(() => {
    if (!auth?.token) return;
    loadDocuments(auth.token);
  }, [auth?.token]);

  useEffect(() => {
    if (!activeDoc?.id || !auth?.token) return undefined;

    socketRef.current?.close();
    const socket = new WebSocket(`${WS_URL}/documents/${activeDoc.id}/?token=${encodeURIComponent(auth.token)}`);
    socketRef.current = socket;
    setStatus("connecting");

    socket.onopen = () => setStatus("live");
    socket.onclose = () => setStatus("offline");
    socket.onerror = () => setStatus("error");
    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      if (payload.type === "snapshot" || payload.type === "document_updated") {
        setActiveDoc(payload.document);
        setDraft(payload.document.content);
        setDocuments((items) =>
          items.map((item) => (item.id === payload.document.id ? payload.document : item)),
        );
      }
      if (payload.type === "snapshot" && payload.users) {
        setActiveUsers(payload.users);
      }
      if (payload.type === "presence") {
        setActiveUsers(payload.users);
        pushActivity(payload.message, "presence");
      }
      if (payload.type === "document_updated") {
        pushActivity(`Version ${payload.document.version} synced`, "sync");
      }
      if (payload.version) {
        setVersions((items) => [payload.version, ...items.filter((item) => item.version !== payload.version.version)]);
      }
      if (payload.conflict) {
        setConflicts((items) => [payload.conflict, ...items]);
        pushActivity(`Conflict detected at ${payload.conflict.location}`, "conflict");
      }
    };

    return () => socket.close();
  }, [activeDoc?.id, auth?.token]);

  async function request(path, options = {}) {
    const response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(auth?.token ? { Authorization: `Bearer ${auth.token}` } : {}),
        ...(options.headers ?? {}),
      },
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Request failed.");
    return data;
  }

  async function submitAuth(event) {
    event.preventDefault();
    setAuthError("");
    try {
      const data = await request(`/auth/${mode}/`, {
        method: "POST",
        body: JSON.stringify(authForm),
        headers: {},
      });
      setAuth(data);
    } catch (error) {
      setAuthError(error.message);
    }
  }

  async function loadDocuments(token = auth?.token) {
    if (!token) return;
    const response = await fetch(`${API_URL}/documents/`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await response.json();
    setDocuments(data.documents ?? []);
    if (data.documents?.length) {
      loadDocument(data.documents[0].id, token);
    }
  }

  async function loadDocument(documentId, token = auth?.token) {
    const response = await fetch(`${API_URL}/documents/${documentId}/`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await response.json();
    setActiveDoc(data.document);
    setDraft(data.document.content);
    setVersions(data.versions);
    setConflicts(data.conflicts);
    setActiveUsers([]);
    setActivityLog([]);
  }

  async function addDocument() {
    const created = await request("/documents/", {
      method: "POST",
      body: JSON.stringify({
        title: "Conflict Intelligence Notes",
        content:
          "Start editing here. Open SyncMind X in two browser windows, sign in as two users, join with the share code, and sync competing edits to see conflict reasoning.",
      }),
    });
    setDocuments((items) => [created, ...items]);
    loadDocument(created.id);
  }

  async function joinDocument(event) {
    event.preventDefault();
    const document = await request("/documents/join/", {
      method: "POST",
      body: JSON.stringify({ session_code: shareCode }),
    });
    setShareCode("");
    setDocuments((items) => [document, ...items.filter((item) => item.id !== document.id)]);
    loadDocument(document.id);
  }

  function rememberSelection() {
    const textarea = textareaRef.current;
    if (!textarea) return;
    setLastSelection({ start: textarea.selectionStart, end: textarea.selectionEnd });
  }

  function sendEdit() {
    if (!activeDoc || socketRef.current?.readyState !== WebSocket.OPEN) return;
    const patch = buildPatch(activeDoc.content, draft, lastSelection);
    socketRef.current.send(
      JSON.stringify({
        type: "edit",
        author: auth.user.username,
        base_version: activeDoc.version,
        ...patch,
      }),
    );
  }

  function revertDraft() {
    if (!activeDoc) return;
    setDraft(activeDoc.content);
  }

  function restoreVersion(version) {
    if (!version || !activeDoc || socketRef.current?.readyState !== WebSocket.OPEN) return;
    socketRef.current.send(
      JSON.stringify({
        type: "edit",
        author: auth.user.username,
        base_version: activeDoc.version,
        start: 0,
        end: activeDoc.content.length,
        text: version.content,
      }),
    );
  }

  async function copyShareCode() {
    if (!activeDoc?.session_code) return;
    await navigator.clipboard.writeText(activeDoc.session_code);
  }

  function logout() {
    socketRef.current?.close();
    setAuth(null);
    setDocuments([]);
    setActiveDoc(null);
    setDraft("");
    setActiveUsers([]);
    setActivityLog([]);
  }

  function pushActivity(message, kind) {
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    setActivityLog((items) => [{ message, kind, time }, ...items].slice(0, 8));
  }

  if (!auth?.token) {
    return (
      <main className="auth-page">
        <section className="auth-hero">
          <div className="brand large">
            <Radio size={30} />
            <div>
              <h1>SyncMind X</h1>
              <span>Real-time collaboration with conflict intelligence</span>
            </div>
          </div>
          <div className="hero-copy">
            <span className="eyebrow">Collaborative editor platform</span>
            <h2>Real-time editing with transparent conflict decisions.</h2>
            <p>SyncMind X combines secure document rooms, WebSocket collaboration, version history, and explainable conflict handling in one polished workspace.</p>
          </div>
          <div className="system-preview" aria-label="System preview">
            <div className="preview-header">
              <span>Conflict engine</span>
              <strong>Operational</strong>
            </div>
            <div className="preview-flow">
              {PIPELINE.map((step, index) => (
                <div className="preview-node" key={step}>
                  <span>{index + 1}</span>
                  <p>{step}</p>
                </div>
              ))}
            </div>
          </div>
          <div className="feature-strip">
            {FEATURES.map(({ icon: Icon, label }) => (
              <span key={label}><Icon size={18} /> {label}</span>
            ))}
          </div>
        </section>

        <section className="auth-panel">
          <div className="auth-card">
            <ShieldCheck size={34} />
            <h2>{mode === "login" ? "Sign in" : "Create account"}</h2>
            <form onSubmit={submitAuth}>
              <label className="field-label" htmlFor="username">Username</label>
              <input
                id="username"
                className="input light"
                value={authForm.username}
                onChange={(event) => setAuthForm({ ...authForm, username: event.target.value })}
                required
              />
              {mode === "register" && (
                <>
                  <label className="field-label" htmlFor="email">Email</label>
                  <input
                    id="email"
                    className="input light"
                    type="email"
                    value={authForm.email}
                    onChange={(event) => setAuthForm({ ...authForm, email: event.target.value })}
                  />
                </>
              )}
              <label className="field-label" htmlFor="password">Password</label>
              <input
                id="password"
                className="input light"
                type="password"
                value={authForm.password}
                onChange={(event) => setAuthForm({ ...authForm, password: event.target.value })}
                required
              />
              {authError && <p className="error-text">{authError}</p>}
              <button className="primary-button" type="submit">
                <KeyRound size={18} />
                {mode === "login" ? "Sign in" : "Register"}
              </button>
            </form>
            <button className="link-button" onClick={() => setMode(mode === "login" ? "register" : "login")}>
              {mode === "login" ? "Need an account? Register" : "Already registered? Sign in"}
            </button>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Radio size={24} />
          <div>
            <h1>SyncMind X</h1>
            <span>Conflict-aware collaboration</span>
          </div>
        </div>

        <div className="user-pill">
          <Users size={18} />
          <div>
            <small>Signed in as</small>
            <span>{auth.user.username}</span>
          </div>
        </div>

        <button className="primary-button" onClick={addDocument}>
          <FilePlus2 size={18} />
          New document
        </button>

        <form className="join-form" onSubmit={joinDocument}>
          <label className="field-label" htmlFor="shareCode">Join with share code</label>
          <div className="join-row">
            <input
              id="shareCode"
              className="input"
              value={shareCode}
              onChange={(event) => setShareCode(event.target.value)}
              placeholder="AB12CD34"
            />
            <button className="icon-button" type="submit" aria-label="Join document">
              <KeyRound size={18} />
            </button>
          </div>
        </form>

        <div className="sidebar-label">Documents</div>
        <section className="document-list" aria-label="Documents">
          {documents.map((doc) => (
            <button
              className={doc.id === activeDoc?.id ? "doc-link active" : "doc-link"}
              key={doc.id}
              onClick={() => loadDocument(doc.id)}
            >
              <span>{doc.title}</span>
              <small>v{doc.version}</small>
            </button>
          ))}
          {!documents.length && <p className="side-empty">No documents yet.</p>}
        </section>

        <button className="logout-button" onClick={logout}>
          <LogOut size={18} />
          Sign out
        </button>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <h2>{activeDoc?.title ?? "Create or join a document"}</h2>
            <span className={`status ${status}`}><Activity size={14} /> {status}</span>
          </div>
          <div className="metrics">
            <span><Network size={16} /> {activeUsersLabel}</span>
            <span><Clock3 size={16} /> {versionLabel}</span>
            <span><AlertTriangle size={16} /> {conflicts.length} conflicts</span>
          </div>
        </header>

        <section className="dashboard-strip">
          <article>
            <Database size={18} />
            <div><strong>{documents.length}</strong><span>Documents</span></div>
          </article>
          <article>
            <Layers3 size={18} />
            <div><strong>{versions.length}</strong><span>Saved versions</span></div>
          </article>
          <article>
            <BrainCircuit size={18} />
            <div><strong>{conflicts.length}</strong><span>Conflict insights</span></div>
          </article>
          <article>
            <Users size={18} />
            <div><strong>{activeUsers.length || 0}</strong><span>Active users</span></div>
          </article>
        </section>

        <div className="editor-grid">
          <section className="editor-panel">
            {activeDoc ? (
              <>
                <div className="share-strip">
                  <div>
                    <strong>Secure collaboration room</strong>
                    <span>Owner: {activeDoc.owner}</span>
                  </div>
                  <button className="copy-code" onClick={copyShareCode}>
                    <code>{activeDoc.session_code}</code>
                    <Copy size={16} />
                  </button>
                </div>
                <div className="editor-toolbar">
                  <span><CheckCircle2 size={15} /> PostgreSQL saved</span>
                  <span><Radio size={15} /> WebSocket {status}</span>
                  <span><Sparkles size={15} /> {wordCount} words</span>
                  <span>{characterCount} characters</span>
                </div>
                <textarea
                  ref={textareaRef}
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  onSelect={rememberSelection}
                  onKeyUp={rememberSelection}
                  spellCheck="true"
                />
                <div className="editor-actions">
                  <button className="secondary-button" onClick={revertDraft}>
                    <RotateCcw size={18} />
                    Revert draft
                  </button>
                  <button className="primary-button" onClick={sendEdit}>
                    <Send size={18} />
                    Sync edit
                  </button>
                </div>
              </>
            ) : (
              <div className="empty-editor">
                <h2>Start a collaborative session</h2>
                <p>Create a document or join a teammate using a share code.</p>
              </div>
            )}
          </section>

          <aside className="inspector">
            <section className="intelligence-panel">
              <div className="panel-heading">
                <div>
                  <h3>Conflict intelligence</h3>
                  <p>Explains concurrent edits instead of silently hiding them.</p>
                </div>
                <BrainCircuit size={22} />
              </div>
              {latestConflict ? (
                <article className="conflict-card">
                  <strong>{latestConflict.location}</strong>
                  <p>{latestConflict.explanation}</p>
                  <div className="conflict-severity">
                    <span>Severity</span>
                    <strong>{latestConflict.server_text && latestConflict.incoming_text ? "High" : "Medium"}</strong>
                  </div>
                  <dl>
                    <dt>Incoming</dt>
                    <dd>{latestConflict.incoming_text || "Deletion or cursor-only edit"}</dd>
                    <dt>Server text</dt>
                    <dd>{latestConflict.server_text || "No retained text"}</dd>
                  </dl>
                  <div className="diff-box">
                    <div>
                      <span>Incoming edit</span>
                      <code>{latestConflict.incoming_text || "Deleted text"}</code>
                    </div>
                    <div>
                      <span>Previous server text</span>
                      <code>{latestConflict.server_text || "No retained server text"}</code>
                    </div>
                  </div>
                </article>
              ) : (
                <div className="empty-state compact">
                  <CheckCircle2 size={20} />
                  <p>No conflicts recorded for this session.</p>
                </div>
              )}
            </section>

            <section>
              <div className="panel-heading">
                <div>
                  <h3>Live participants</h3>
                  <p>Presence is broadcast from the WebSocket room.</p>
                </div>
                <Users size={22} />
              </div>
              <div className="participant-list">
                {(activeUsers.length ? activeUsers : [auth.user.username]).map((user) => (
                  <div key={user}>
                    <span>{user.slice(0, 2).toUpperCase()}</span>
                    <p>{user}</p>
                  </div>
                ))}
              </div>
            </section>

            <section>
              <div className="panel-heading">
                <div>
                  <h3>Version history</h3>
                  <p>Click any version to restore it through the same sync engine.</p>
                </div>
                <GitBranch size={22} />
              </div>
              <div className="timeline">
                {versions.map((item) => (
                  <button className="timeline-item" key={`${item.version}-${item.created_at}`} onClick={() => restoreVersion(item)}>
                    <strong>v{item.version}</strong>
                    <span>{item.author}</span>
                    <small>{item.reason}</small>
                  </button>
                ))}
                {!versions.length && <p className="empty-state">No saved versions yet.</p>}
              </div>
            </section>

            <section>
              <div className="panel-heading">
                <div>
                  <h3>System workflow</h3>
                  <p>What happens when a user clicks Sync edit.</p>
                </div>
                <Network size={22} />
              </div>
              <div className="workflow-list">
                {PIPELINE.map((step, index) => (
                  <div key={step}>
                    <span>{index + 1}</span>
                    <p>{step}</p>
                  </div>
                ))}
              </div>
            </section>

            <section>
              <div className="panel-heading">
                <div>
                  <h3>Activity stream</h3>
                  <p>Live events from sync, presence, and conflicts.</p>
                </div>
                <Activity size={22} />
              </div>
              <div className="activity-list">
                {activityLog.map((item) => (
                  <div className={`activity-item ${item.kind}`} key={`${item.time}-${item.message}`}>
                    <span>{item.time}</span>
                    <p>{item.message}</p>
                  </div>
                ))}
                {!activityLog.length && <p className="empty-state">No activity yet. Sync an edit or join another user.</p>}
              </div>
            </section>
          </aside>
        </div>
      </section>
    </main>
  );
}

function useStoredAuth() {
  const [auth, setAuthState] = useState(() => {
    const raw = localStorage.getItem("syncmind.auth");
    return raw ? JSON.parse(raw) : null;
  });

  function setAuth(nextAuth) {
    if (nextAuth) {
      localStorage.setItem("syncmind.auth", JSON.stringify(nextAuth));
    } else {
      localStorage.removeItem("syncmind.auth");
    }
    setAuthState(nextAuth);
  }

  return [auth, setAuth];
}

function buildPatch(before, after, selection) {
  if (before === after) {
    return { start: selection.start, end: selection.end, text: "" };
  }

  let start = 0;
  while (start < before.length && start < after.length && before[start] === after[start]) {
    start += 1;
  }

  let beforeEnd = before.length - 1;
  let afterEnd = after.length - 1;
  while (beforeEnd >= start && afterEnd >= start && before[beforeEnd] === after[afterEnd]) {
    beforeEnd -= 1;
    afterEnd -= 1;
  }

  return {
    start,
    end: beforeEnd + 1,
    text: after.slice(start, afterEnd + 1),
  };
}

export default App;
