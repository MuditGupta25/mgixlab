import React, { useEffect, useState, useCallback } from "react";

const TOKEN_KEY = "mgixlab_auth_token";
const ACTIVE_PROJECT_KEY = "mgixlab_active_project_id";
const LOCAL_RECOVERY_KEY = "mgixlab_local_recovery_v1";

export default function AuthProjectsBar({ apiBase = "", getCurrentCircuit, onLoadCircuit }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) || "");
  const [user, setUser] = useState(null);
  const [projects, setProjects] = useState([]);
  const [activeProject, setActiveProject] = useState(null);
  const [saveStatus, setSaveStatus] = useState("");
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [showProjectsDrawer, setShowProjectsDrawer] = useState(false);

  // Auth modal state
  const [authTab, setAuthTab] = useState("signup"); // "signup" | "login"
  const [signupStep, setSignupStep] = useState(1); // 1: Email -> 2: OTP -> 3: Details
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [devOtpHint, setDevOtpHint] = useState("");
  const [regToken, setRegToken] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("Engineer");
  const [organization, setOrganization] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);

  // Save modal/title state
  const [projectTitle, setProjectTitle] = useState("Untitled Circuit");
  const [projectDesc, setProjectDesc] = useState("");

  const authFetch = useCallback(
    async (path, options = {}, overrideToken = null) => {
      const activeTok = overrideToken !== null ? overrideToken : token;
      const res = await fetch(`${apiBase}${path}`, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          ...(activeTok ? { Authorization: `Bearer ${activeTok}` } : {}),
          ...(options.headers || {}),
        },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || `Request failed (${res.status})`);
      }
      return data;
    },
    [apiBase, token]
  );

  const refreshProjects = useCallback(
    async (overrideToken = null) => {
      try {
        const data = await authFetch("/api/projects", {}, overrideToken);
        setProjects(data.projects || []);
      } catch {
        // Ignore if signed out
      }
    },
    [authFetch]
  );

  // Restore user session on mount
  useEffect(() => {
    if (!token) {
      setUser(null);
      setProjects([]);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const meRes = await authFetch("/api/auth/me");
        if (cancelled) return;
        setUser(meRes.user);
        await refreshProjects();
        const savedId = localStorage.getItem(ACTIVE_PROJECT_KEY);
        if (savedId) {
          const pRes = await authFetch(`/api/projects/${savedId}`);
          if (!cancelled && pRes.project) {
            setActiveProject(pRes.project);
            setProjectTitle(pRes.project.title);
            setProjectDesc(pRes.project.description || "");
          }
        }
      } catch {
        if (!cancelled) {
          localStorage.removeItem(TOKEN_KEY);
          setToken("");
          setUser(null);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, authFetch, refreshProjects]);

  // Continuous local draft backup so accidental refresh never wipes unsaved work
  useEffect(() => {
    const timer = setInterval(() => {
      if (!getCurrentCircuit) return;
      try {
        const snap = getCurrentCircuit();
        if (snap && Array.isArray(snap.components) && snap.components.length > 0) {
          localStorage.setItem(LOCAL_RECOVERY_KEY, JSON.stringify({ title: projectTitle, circuit: snap, ts: Date.now() }));
        }
      } catch {
        // Ignore storage quota errors
      }
    }, 5000);
    return () => clearInterval(timer);
  }, [getCurrentCircuit, projectTitle]);

  const handleSaveProject = useCallback(
    async (forceNew = false) => {
      if (!user) {
        setAuthTab("signup");
        setShowAuthModal(true);
        return;
      }
      if (!getCurrentCircuit) return;
      setSaveStatus("Saving...");
      try {
        const circuit = getCurrentCircuit();
        if (activeProject && !forceNew) {
          const res = await authFetch(`/api/projects/${activeProject.id}`, {
            method: "PUT",
            body: JSON.stringify({ title: projectTitle, description: projectDesc, circuit }),
          });
          setActiveProject(res.project);
        } else {
          const res = await authFetch("/api/projects", {
            method: "POST",
            body: JSON.stringify({ title: projectTitle, description: projectDesc, circuit }),
          });
          setActiveProject(res.project);
          localStorage.setItem(ACTIVE_PROJECT_KEY, String(res.project.id));
        }
        await refreshProjects();
        setSaveStatus("Saved ✓");
        setTimeout(() => setSaveStatus(""), 2500);
      } catch (err) {
        setSaveStatus("Save failed");
        alert(err.message);
      }
    },
    [user, getCurrentCircuit, activeProject, projectTitle, projectDesc, authFetch, refreshProjects]
  );

  // Ctrl+S / Cmd+S shortcut to save project
  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        handleSaveProject(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handleSaveProject]);

  // Auto-save to cloud every 20 seconds when signed in with an active project
  useEffect(() => {
    if (!user || !activeProject || !getCurrentCircuit) return;
    const autoTimer = setInterval(async () => {
      try {
        const circuit = getCurrentCircuit();
        if (!circuit?.components?.length) return;
        await authFetch(`/api/projects/${activeProject.id}`, {
          method: "PUT",
          body: JSON.stringify({ title: projectTitle, description: projectDesc, circuit }),
        });
        setSaveStatus("Auto-saved ✓");
        setTimeout(() => setSaveStatus(""), 2000);
      } catch {
        // Silent retry on next interval
      }
    }, 20000);
    return () => clearInterval(autoTimer);
  }, [user, activeProject, getCurrentCircuit, projectTitle, projectDesc, authFetch]);

  const handleRequestOtp = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthBusy(true);
    try {
      const res = await authFetch("/api/auth/request-otp", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setDevOtpHint(res.dev_otp || "");
      setSignupStep(2);
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthBusy(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthBusy(true);
    try {
      const res = await authFetch("/api/auth/verify-otp", {
        method: "POST",
        body: JSON.stringify({ email, otp }),
      });
      setRegToken(res.registration_token);
      setSignupStep(3);
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthBusy(false);
    }
  };

  const handleCompleteRegistration = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthBusy(true);
    try {
      const res = await authFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          email,
          registration_token: regToken,
          full_name: fullName,
          role,
          organization,
          password,
        }),
      });
      localStorage.setItem(TOKEN_KEY, res.token);
      setToken(res.token);
      setUser(res.user);
      setShowAuthModal(false);
      // Immediately save whatever circuit is currently on the board to the brand-new account!
      if (getCurrentCircuit) {
        const circuit = getCurrentCircuit();
        if (circuit?.components?.length > 0) {
          const saved = await authFetch(
            "/api/projects",
            {
              method: "POST",
              body: JSON.stringify({ title: projectTitle, description: projectDesc, circuit }),
            },
            res.token
          );
          setActiveProject(saved.project);
          localStorage.setItem(ACTIVE_PROJECT_KEY, String(saved.project.id));
          await refreshProjects(res.token);
          setSaveStatus("Saved ✓");
        }
      }
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthBusy(false);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthBusy(true);
    try {
      const res = await authFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem(TOKEN_KEY, res.token);
      setToken(res.token);
      setUser(res.user);
      setShowAuthModal(false);
      await refreshProjects(res.token);
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthBusy(false);
    }
  };

  const handleOpenProject = async (projId) => {
    try {
      const res = await authFetch(`/api/projects/${projId}`);
      if (res.project && onLoadCircuit) {
        onLoadCircuit(res.project.circuit);
        setActiveProject(res.project);
        setProjectTitle(res.project.title);
        setProjectDesc(res.project.description || "");
        localStorage.setItem(ACTIVE_PROJECT_KEY, String(res.project.id));
        setShowProjectsDrawer(false);
      }
    } catch (err) {
      alert(err.message);
    }
  };

  const handleDeleteProject = async (projId) => {
    if (!window.confirm("Delete this saved project permanently?")) return;
    try {
      await authFetch(`/api/projects/${projId}`, { method: "DELETE" });
      if (activeProject?.id === projId) {
        setActiveProject(null);
        localStorage.removeItem(ACTIVE_PROJECT_KEY);
      }
      await refreshProjects();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(ACTIVE_PROJECT_KEY);
    setToken("");
    setUser(null);
    setActiveProject(null);
    setProjects([]);
  };

  return (
    <>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginLeft: 8 }}>
        <input
          value={projectTitle}
          onChange={(e) => setProjectTitle(e.target.value)}
          title="Project Name"
          style={{
            background: "#0f172a",
            color: "#e2e8f0",
            border: "1px solid #334155",
            borderRadius: 6,
            padding: "4px 8px",
            fontSize: 12,
            width: 145,
          }}
        />

        <button
          onClick={() => handleSaveProject(false)}
          style={{
            background: "#0284c7",
            color: "#fff",
            border: "none",
            borderRadius: 6,
            padding: "5px 10px",
            fontSize: 12,
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          {saveStatus || "Save"}
        </button>

        {user ? (
          <>
            <button
              onClick={() => {
                refreshProjects();
                setShowProjectsDrawer(true);
              }}
              style={{
                background: "#1e293b",
                color: "#38bdf8",
                border: "1px solid #334155",
                borderRadius: 6,
                padding: "5px 10px",
                fontSize: 12,
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              My Projects ({projects.length})
            </button>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 6,
                background: "#0f172a",
                border: "1px solid #334155",
                borderRadius: 6,
                padding: "4px 8px",
                fontSize: 12,
                color: "#cbd5e1",
              }}
            >
              <span>{user.full_name}</span>
              <button
                onClick={handleLogout}
                style={{
                  background: "transparent",
                  color: "#f87171",
                  border: "none",
                  fontSize: 11,
                  cursor: "pointer",
                  padding: 0,
                }}
              >
                Logout
              </button>
            </div>
          </>
        ) : (
          <button
            onClick={() => {
              setAuthError("");
              setSignupStep(1);
              setAuthTab("signup");
              setShowAuthModal(true);
            }}
            style={{
              background: "#10b981",
              color: "#052e16",
              border: "none",
              borderRadius: 6,
              padding: "5px 11px",
              fontSize: 12,
              fontWeight: 700,
              cursor: "pointer",
            }}
          >
            Sign In / Create Account
          </button>
        )}
      </div>

      {/* 3-Step OTP Signup & Login Modal */}
      {showAuthModal && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(2, 6, 23, 0.78)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 9999,
          }}
        >
          <div
            style={{
              background: "#0f172a",
              border: "1px solid #334155",
              borderRadius: 12,
              width: 420,
              maxWidth: "94vw",
              padding: 22,
              color: "#f8fafc",
              boxShadow: "0 20px 50px rgba(0,0,0,0.6)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <strong style={{ fontSize: 16 }}>MGIXLAB Cloud Account</strong>
              <button
                onClick={() => setShowAuthModal(false)}
                style={{ background: "transparent", border: "none", color: "#94a3b8", fontSize: 18, cursor: "pointer" }}
              >
                ×
              </button>
            </div>

            <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
              <button
                onClick={() => {
                  setAuthTab("signup");
                  setAuthError("");
                }}
                style={{
                  flex: 1,
                  padding: "7px 0",
                  borderRadius: 6,
                  border: "1px solid #334155",
                  background: authTab === "signup" ? "#0284c7" : "#1e293b",
                  color: "#fff",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                Create Account (OTP)
              </button>
              <button
                onClick={() => {
                  setAuthTab("login");
                  setAuthError("");
                }}
                style={{
                  flex: 1,
                  padding: "7px 0",
                  borderRadius: 6,
                  border: "1px solid #334155",
                  background: authTab === "login" ? "#0284c7" : "#1e293b",
                  color: "#fff",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                Sign In
              </button>
            </div>

            {authError && (
              <div
                style={{
                  background: "rgba(239,68,68,0.15)",
                  border: "1px solid #ef4444",
                  color: "#fca5a5",
                  borderRadius: 6,
                  padding: "8px 10px",
                  fontSize: 12,
                  marginBottom: 12,
                }}
              >
                {authError}
              </div>
            )}

            {authTab === "signup" ? (
              <>
                <div style={{ display: "flex", gap: 6, marginBottom: 14, fontSize: 11 }}>
                  <span style={{ flex: 1, padding: 5, borderRadius: 4, textAlign: "center", background: signupStep >= 1 ? "#0369a1" : "#1e293b" }}>
                    1. Email ID
                  </span>
                  <span style={{ flex: 1, padding: 5, borderRadius: 4, textAlign: "center", background: signupStep >= 2 ? "#0369a1" : "#1e293b" }}>
                    2. Verify OTP
                  </span>
                  <span style={{ flex: 1, padding: 5, borderRadius: 4, textAlign: "center", background: signupStep >= 3 ? "#0369a1" : "#1e293b" }}>
                    3. Your Details
                  </span>
                </div>

                {signupStep === 1 && (
                  <form onSubmit={handleRequestOtp} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    <label style={{ fontSize: 12, color: "#cbd5e1" }}>Email Address</label>
                    <input
                      type="email"
                      required
                      placeholder="you@example.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                    />
                    <button
                      type="submit"
                      disabled={authBusy}
                      style={{ background: "#10b981", color: "#052e16", border: "none", borderRadius: 6, padding: 9, fontWeight: 700, cursor: "pointer" }}
                    >
                      {authBusy ? "Sending OTP..." : "Send 6-Digit OTP"}
                    </button>
                  </form>
                )}

                {signupStep === 2 && (
                  <form onSubmit={handleVerifyOtp} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    <div style={{ fontSize: 12, color: "#94a3b8" }}>
                      Enter the 6-digit verification code sent to <strong>{email}</strong>
                    </div>
                    {devOtpHint && (
                      <div style={{ background: "rgba(16,185,129,0.15)", border: "1px solid #10b981", borderRadius: 6, padding: 8, fontSize: 12, color: "#6ee7b7" }}>
                        Dev Preview OTP (SMTP not configured): <strong>{devOtpHint}</strong>
                      </div>
                    )}
                    <input
                      type="text"
                      required
                      maxLength={6}
                      placeholder="123456"
                      value={otp}
                      onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                      style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 10, color: "#fff", fontSize: 18, letterSpacing: 6, textAlign: "center" }}
                    />
                    <button
                      type="submit"
                      disabled={authBusy}
                      style={{ background: "#10b981", color: "#052e16", border: "none", borderRadius: 6, padding: 9, fontWeight: 700, cursor: "pointer" }}
                    >
                      {authBusy ? "Verifying..." : "Verify OTP"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setSignupStep(1)}
                      style={{ background: "transparent", border: "none", color: "#38bdf8", fontSize: 12, cursor: "pointer" }}
                    >
                      Change email / Resend code
                    </button>
                  </form>
                )}

                {signupStep === 3 && (
                  <form onSubmit={handleCompleteRegistration} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    <input
                      type="text"
                      required
                      placeholder="Full Name"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                    />
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                    >
                      <option value="Student">Student</option>
                      <option value="Hardware Engineer">Hardware / Embedded Engineer</option>
                      <option value="Researcher">Researcher / Educator</option>
                      <option value="Maker">Hobbyist / Maker</option>
                    </select>
                    <input
                      type="text"
                      placeholder="College / Company (optional)"
                      value={organization}
                      onChange={(e) => setOrganization(e.target.value)}
                      style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                    />
                    <input
                      type="password"
                      required
                      minLength={6}
                      placeholder="Create Password (min 6 chars)"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                    />
                    <button
                      type="submit"
                      disabled={authBusy}
                      style={{ background: "#10b981", color: "#052e16", border: "none", borderRadius: 6, padding: 10, fontWeight: 700, cursor: "pointer" }}
                    >
                      {authBusy ? "Creating Account..." : "Create Account & Save Work"}
                    </button>
                  </form>
                )}
              </>
            ) : (
              <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <input
                  type="email"
                  required
                  placeholder="Email Address"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                />
                <input
                  type="password"
                  required
                  placeholder="Password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  style={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6, padding: 9, color: "#fff" }}
                />
                <button
                  type="submit"
                  disabled={authBusy}
                  style={{ background: "#0284c7", color: "#fff", border: "none", borderRadius: 6, padding: 10, fontWeight: 700, cursor: "pointer" }}
                >
                  {authBusy ? "Signing In..." : "Sign In"}
                </button>
              </form>
            )}
          </div>
        </div>
      )}

      {/* Saved Projects Drawer */}
      {showProjectsDrawer && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(2, 6, 23, 0.72)",
            display: "flex",
            justifyContent: "flex-end",
            zIndex: 9999,
          }}
        >
          <div
            style={{
              background: "#0f172a",
              borderLeft: "1px solid #334155",
              width: 420,
              maxWidth: "94vw",
              height: "100%",
              padding: 20,
              color: "#f8fafc",
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <strong style={{ fontSize: 16 }}>My Saved Circuits ({projects.length})</strong>
              <button
                onClick={() => setShowProjectsDrawer(false)}
                style={{ background: "transparent", border: "none", color: "#94a3b8", fontSize: 20, cursor: "pointer" }}
              >
                ×
              </button>
            </div>

            <div style={{ display: "flex", gap: 8, marginBottom: 14 }}>
              <button
                onClick={() => handleSaveProject(true)}
                style={{ flex: 1, background: "#0284c7", color: "#fff", border: "none", borderRadius: 6, padding: "7px 10px", fontSize: 12, fontWeight: 600, cursor: "pointer" }}
              >
                + Save Copy As New
              </button>
              <button
                onClick={() => {
                  setActiveProject(null);
                  setProjectTitle("New Circuit");
                  localStorage.removeItem(ACTIVE_PROJECT_KEY);
                  if (onLoadCircuit) onLoadCircuit({ components: [], wires: [] });
                  setShowProjectsDrawer(false);
                }}
                style={{ background: "#1e293b", color: "#e2e8f0", border: "1px solid #334155", borderRadius: 6, padding: "7px 10px", fontSize: 12, cursor: "pointer" }}
              >
                Blank Board
              </button>
            </div>

            <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 10 }}>
              {projects.length === 0 ? (
                <div style={{ color: "#94a3b8", fontSize: 13, textAlign: "center", marginTop: 40 }}>
                  No saved circuits yet. Click <strong>Save</strong> in the top bar to save your current board!
                </div>
              ) : (
                projects.map((p) => (
                  <div
                    key={p.id}
                    style={{
                      background: activeProject?.id === p.id ? "#1e293b" : "#0b1220",
                      border: `1px solid ${activeProject?.id === p.id ? "#38bdf8" : "#1e293b"}`,
                      borderRadius: 8,
                      padding: 12,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <strong style={{ fontSize: 14 }}>{p.title}</strong>
                      <span style={{ fontSize: 11, color: "#94a3b8" }}>
                        {new Date(p.updated_at * 1000).toLocaleString()}
                      </span>
                    </div>
                    <div style={{ fontSize: 12, color: "#94a3b8", marginTop: 4 }}>
                      {p.component_count} components · {p.wire_count} wires
                    </div>
                    <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
                      <button
                        onClick={() => handleOpenProject(p.id)}
                        style={{ background: "#10b981", color: "#052e16", border: "none", borderRadius: 5, padding: "5px 12px", fontSize: 12, fontWeight: 700, cursor: "pointer" }}
                      >
                        Open Circuit
                      </button>
                      <button
                        onClick={() => handleDeleteProject(p.id)}
                        style={{ background: "transparent", color: "#f87171", border: "1px solid #7f1d1d", borderRadius: 5, padding: "5px 10px", fontSize: 12, cursor: "pointer" }}
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
