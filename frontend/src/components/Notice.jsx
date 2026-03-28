export function Notice({ variant = "info", children }) {
  if (!children) {
    return null;
  }

  return <div className={`notice ${variant}`}>{children}</div>;
}
