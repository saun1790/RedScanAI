import Link from 'next/link'

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24 bg-gradient-to-b from-background to-muted">
      <div className="text-center space-y-6 max-w-4xl">
        <h1 className="text-6xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-primary to-primary/60">
          OPT - OpenPenTest v4.0
        </h1>
        <p className="text-xl text-muted-foreground">
          Comprehensive web security testing with AI-powered analysis
        </p>
        <p className="text-sm text-muted-foreground">
          11 scanning phases • Nuclei integration • Multi-AI provider support
        </p>
        <div className="flex gap-4 justify-center pt-6">
          <Link
            href="/auth/login"
            className="px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90 transition"
          >
            Sign In
          </Link>
          <Link
            href="/auth/register"
            className="px-6 py-3 border border-primary text-primary rounded-lg hover:bg-primary/10 transition"
          >
            Get Started
          </Link>
        </div>
        <div className="pt-12 grid grid-cols-3 gap-6 text-sm">
          <div className="p-4 rounded-lg border">
            <div className="font-bold text-lg">OpenAI</div>
            <div className="text-muted-foreground">GPT-4.5, o1-preview</div>
          </div>
          <div className="p-4 rounded-lg border">
            <div className="font-bold text-lg">Claude</div>
            <div className="text-muted-foreground">Opus 4.5, Sonnet 4.5</div>
          </div>
          <div className="p-4 rounded-lg border">
            <div className="font-bold text-lg">Gemini</div>
            <div className="text-muted-foreground">2.5 Preview (FREE)</div>
          </div>
        </div>
      </div>
    </main>
  )
}
