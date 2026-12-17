import { useState, useEffect } from "react";
import {
  Routes,
  Route,
  Link,
  NavLink,
  useNavigate,
  useLocation,
  Navigate,
} from "react-router-dom";
import {
  ArrowRight,
  ChevronDown,
  LogOut,
  Trash2,
  Plus,
  History,
} from "lucide-react";
import { useAuth, supabase } from "./context/AuthContext";
import AuthModal from "./components/AuthModal";
import { api } from "./services/api";
import Landing from "./pages/Landing";
import { Workspace, History as Records } from "./pages/Workspace";
import Result from "./pages/Result";
import { Logo, date, ErrorNote } from "./components/Shared";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";

function Policy({ privacy }) {
  return (
    <article className="narrow legal">
      <div className="overline">RoleVellum</div>
      <h1>{privacy ? "Privacy" : "Terms of use"}</h1>
      {privacy ? (
        <>
          <h3>Information we process</h3>
          <p>
            We use Supabase to sign you in and store extracted resume content,
            job requirements, optional answers and results. Groq may receive
            relevant resume excerpts, job requirements and confirmed metrics to
            select questions, rewrite lines and suggest improvements. Embedding,
            grammar and scoring run on our server. Review your document and
            remove information you don’t want processed before uploading.
          </p>
          <h3>Your controls</h3>
          <p>
            Remove individual results from History. To remove your account,
            drafts and results, choose Delete my account and data in the account
            menu. Deleting a result or account does not reset monthly usage.
          </p>
          <h3>Usage records</h3>
          <p>
            Keyed identifiers for your email and account are retained separately
            to enforce the monthly limit. The shared AI budget uses aggregate
            daily amounts. We log stage durations for troubleshooting.
          </p>
        </>
      ) : (
        <>
          <h3>Using the service</h3>
          <p>
            Only upload information you have permission to use. Check all text,
            links and formatting before submitting your resume. You are
            responsible for the accuracy of your application.
          </p>
          <h3>Limits and availability</h3>
          <p>
            Two optimizations are available per calendar month in India. New
            results with no wording changes, failed requests, edits and
            downloads are free. Changed results can have the same score. Limited
            AI availability may lead to rule-based suggestions.
          </p>
          <h3>Score estimates</h3>
          <p>
            RoleVellum measures how closely the text matches the job description
            using its own formula. Employers may use other criteria. We cannot
            guarantee an interview, screening outcome or job.
          </p>
        </>
      )}
      <Link to="/">Back to RoleVellum</Link>
    </article>
  );
}
export default function App() {
  const { user, loading, signOut } = useAuth(),
    [mode, open] = useState(),
    [quota, set] = useState(),
    [usageError, setUsageError] = useState(""),
    [completed, setCompleted] = useState(null),
    [error, fail] = useState(""),
    [menu, toggle] = useState(false);
  const navigate = useNavigate(),
    { pathname, hash } = useLocation();
  const publicPage = ["/", "/terms", "/privacy"].includes(pathname);
  // Hand the streamed result to its first view only, without writing resume
  // content to browser storage or the browser's history state.
  useEffect(() => {
    if (pathname !== "/rewrite" || completed?.owner !== user?.id) {
      setCompleted(null);
    }
  }, [pathname, user?.id, completed]);
  const refresh = () => {
    if (user)
      api("/usage")
        .then((value) => {
          set(value);
          setUsageError("");
        })
        .catch((e) => setUsageError("Couldn’t load usage. " + e.message));
  };
  useEffect(() => {
    toggle(false);
    if (!hash) window.scrollTo(0, 0);
    document.title =
      {
        "": "RoleVellum — Tailor your resume to the job",
        history: "Resume history · RoleVellum",
        rewrite: "Resume studio · RoleVellum",
        privacy: "Privacy · RoleVellum",
        terms: "Terms · RoleVellum",
      }[pathname.split("/")[1]] || "RoleVellum";
  }, [pathname, hash]);
  useEffect(() => {
    set(null);
    setUsageError("");
    open(null);
    fail("");
    refresh();
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, [user?.id]);
  useEffect(() => {
    if (!menu) return;
    const close = (e) => {
      if (
        e.key === "Escape" ||
        (e.type === "click" && !e.target.closest(".account"))
      )
        toggle(false);
    };
    document.addEventListener("click", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("click", close);
      document.removeEventListener("keydown", close);
    };
  }, [menu]);
  async function erase() {
    if (
      !confirm(
        "Permanently delete your login and all drafts and results? Monthly usage is retained. This cannot be undone.",
      )
    )
      return;
    try {
      await api("/account", "DELETE");
      await supabase.auth.signOut({ scope: "local" });
      location.replace("/");
    } catch (e) {
      fail(e.message);
    }
  }
  const start = () => (user ? navigate("/rewrite") : open("signup"));
  if (loading)
    return (
      <div className="loading">
        <Logo />
      </div>
    );
  return (
    <div className={publicPage ? "public" : "studio"}>
      <header>
        <nav className="wrap">
          <Logo />
          {publicPage ? (
            <div className="links">
              <a href="/#how">How it works</a>
              <a href="/#example">Example</a>
              <a href="/#faq">FAQ</a>
            </div>
          ) : (
            <div className="links private">
              <NavLink to="/rewrite">
                <Plus />
                New resume
              </NavLink>
              <NavLink to="/history">
                <History />
                History
              </NavLink>
            </div>
          )}
          {user ? (
            <>
              {publicPage ? (
                <button className="primary push" onClick={start}>
                  Open studio <ArrowRight />
                </button>
              ) : (
                <div className="quota push">
                  {quota && (
                    <>
                      <b>{quota.left} of 2 left</b>
                      <small>Resets {date(quota.reset)} IST</small>
                    </>
                  )}
                </div>
              )}
              <div className="account">
                <button
                  className="person"
                  aria-label="Account menu"
                  aria-expanded={menu}
                  onClick={() => toggle(!menu)}
                >
                  {user.email?.[0]?.toUpperCase() || "R"}
                  <ChevronDown />
                </button>
                {menu && (
                  <div className="popover card">
                    <small>{user.email}</small>
                    {quota && (
                      <p>
                        {quota.left} of 2 left · Resets {date(quota.reset)} IST
                      </p>
                    )}
                    <Link to="/history">
                      <History /> History
                    </Link>
                    <button
                      onClick={() =>
                        signOut()
                          .then(() => navigate("/"))
                          .catch((e) => fail(e.message))
                      }
                    >
                      <LogOut />
                      Sign out
                    </button>
                    <button className="danger" onClick={erase}>
                      <Trash2 />
                      Delete my account and data
                    </button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="actions push">
              <button className="plain" onClick={() => open("login")}>
                Sign in
              </button>
              <button className="primary" onClick={start}>
                Get started <ArrowRight />
              </button>
            </div>
          )}
        </nav>
      </header>
      <main
        key={user?.id || "guest"}
        className={publicPage ? "" : "wrap content"}
      >
        <ErrorNote message={error} />
        {user && <ErrorNote message={usageError} />}
        <Routes>
          <Route path="/" element={<Landing start={start} />} />
          <Route path="/privacy" element={<Policy privacy />} />
          <Route path="/terms" element={<Policy />} />
          {user && (
            <>
              <Route
                path="/rewrite"
                element={
                  <Workspace
                    quota={quota}
                    refresh={refresh}
                    onComplete={(done) => setCompleted({ ...done, owner: user.id })}
                  />
                }
              />
              <Route path="/history" element={<Records refreshUsage={refresh} />} />
              <Route
                path="/history/:id"
                element={
                  <Result
                    key={pathname}
                    initialResult={
                      completed?.owner === user.id && pathname === "/history/" + completed.id
                        ? completed.result
                        : undefined
                    }
                  />
                }
              />
            </>
          )}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="wrap">
        <Logo />
        <small>© {new Date().getFullYear()} RoleVellum</small>
        <Link className="push" to="/privacy">
          Privacy
        </Link>
        <Link to="/terms">Terms</Link>
      </footer>
      {mode && !user && (
        <AuthModal mode={mode} onModeChange={open} onClose={() => open(null)} />
      )}
    </div>
  );
}
