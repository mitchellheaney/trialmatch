/** "or" on a ruled line, between Google sign-in and the email fields. */
export function AuthDivider() {
  return (
    <div className="flex items-center gap-3">
      <span className="h-px flex-1 bg-rule" />
      <span className="field-label">or with email</span>
      <span className="h-px flex-1 bg-rule" />
    </div>
  );
}
