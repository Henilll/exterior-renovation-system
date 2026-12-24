export default function App() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-white/60">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div>
            <p className="text-lg font-semibold tracking-tight">FacadePlan</p>
            <p className="text-xs text-ink/60">
              AI-Based Exterior House Renovation &amp; Cost Estimation
            </p>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          Plan your house exterior renovation
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-ink/70">
          Upload a photo of your house, apply renovation materials to each
          section, preview the new look, and get a transparent cost estimate
          before construction begins.
        </p>
      </main>
    </div>
  );
}
