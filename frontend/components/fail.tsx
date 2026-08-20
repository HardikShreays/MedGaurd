export function Fail({ msg }: { msg: string }) {
  return (
    <div className="rounded-2xl border border-crit/40 bg-crit/10 p-6">
      <p className="font-serif text-2xl">Backend not reachable</p>
      <p className="mt-2 font-mono text-sm text-mute">
        Start FastAPI on :8000, then refresh. ({msg})
      </p>
    </div>
  );
}
