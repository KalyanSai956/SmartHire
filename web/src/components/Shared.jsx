import { FileText, X, ArrowRight, Check, CircleAlert } from "lucide-react";
import { Link } from "react-router-dom";
export const date = (s) =>
  new Date(s).toLocaleDateString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
export function Logo() {
  return (
    <Link className="brand" to="/">
      <img width="34" height="34" src="/mark.svg" alt="" />
      RoleVellum
    </Link>
  );
}
export function ErrorNote({ message }) {
  return message ? (
    <div role="alert" className="error">
      <CircleAlert />
      {message}
    </div>
  ) : null;
}
export function Tags({ items = [], missing = false }) {
  return (
    <div className={"tags " + (missing ? "missing" : "")}>
      {items.length ? (
        items.map((t) => (
          <span key={t}>
            {missing ? <X /> : <Check />}
            {t}
          </span>
        ))
      ) : (
        <small>None</small>
      )}
    </div>
  );
}
export function Score({ value }) {
  return (
    <div className="ring" style={{ "--value": value + "%" }}>
      <div>
        <b>{value}</b>
        <small>out of 100</small>
      </div>
    </div>
  );
}
export function Empty() {
  return (
    <div className="card center empty">
      <span className="tile">
        <FileText />
      </span>
      <h2>No saved resumes yet</h2>
      <p>Finished results will appear here, ready to review or download.</p>
      <Link className="button primary" to="/rewrite">
        Tailor a resume <ArrowRight />
      </Link>
    </div>
  );
}
