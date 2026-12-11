import { useState } from 'react'
import {
  Compass,
  GitCompareArrows,
  ListChecks,
  LoaderCircle,
  Tag,
  Target,
} from 'lucide-react'
import { classifyResearchTopic, fetchPrompts } from '../services/api.js'

const COMPLEXITY_STYLES = {
  Beginner: 'border-rm-line bg-rm-surface-muted text-rm-success',
  Intermediate: 'border-rm-line bg-rm-surface-muted text-rm-warning',
  Advanced: 'border-rm-line-strong bg-rm-cyan-soft text-rm-cyan',
}

export default function ClassificationPanel({ classification, input }) {
  const [promptComparisons, setPromptComparisons] = useState([])
  const [isComparingPrompts, setIsComparingPrompts] = useState(false)
  const [promptComparisonError, setPromptComparisonError] = useState('')

  if (!classification) return null

  async function comparePromptVersions() {
    setPromptComparisons([])
    setPromptComparisonError('')
    setIsComparingPrompts(true)
    try {
      const { prompts } = await fetchPrompts()
      if (!Array.isArray(prompts) || prompts.length !== 3) {
        throw new Error('The backend did not return all three prompt versions.')
      }

      const results = []
      for (const prompt of prompts) {
        const response = await classifyResearchTopic(input, prompt.id)
        if (!response?.classification) {
          throw new Error(`${prompt.label || prompt.id} returned no classification.`)
        }
        results.push(response.classification)
        setPromptComparisons([...results])
      }
    } catch (error) {
      setPromptComparisonError(
        error.message || 'Could not compare the three prompt versions.',
      )
    } finally {
      setIsComparingPrompts(false)
    }
  }

  const complexityStyle =
    COMPLEXITY_STYLES[classification.research_complexity] ||
    'border-rm-line bg-rm-surface-muted text-rm-ink'

  return (
    <section className="space-y-4">
      {/* A. Research Classification */}
      <div className="rm-surface rounded-xl border p-4 sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-rm-line pb-4">
          <div className="flex items-center gap-2.5">
            <div className="rm-core-frame h-9 w-9 rounded-lg">
              <Compass className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-rm-ink">
                Research Classification
              </h3>
              <p className="text-xs text-rm-muted">
                {classification.prompt_label || classification.prompt_version}
                {input ? ` • ${input.start_year}–${input.end_year} • ${input.paper_count} papers` : ''}
              </p>
            </div>
          </div>

          <span
            className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-semibold ${complexityStyle}`}
          >
            Complexity: {classification.research_complexity}
          </span>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rm-surface-muted rounded-lg border p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-rm-muted">
              Research Domain
            </p>
            <p className="mt-1 text-sm font-semibold text-rm-ink [overflow-wrap:anywhere]">
              {classification.research_domain}
            </p>
          </div>

          <div className="rm-surface-muted rounded-lg border p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-rm-muted">
              Research Subdomain
            </p>
            <p className="mt-1 text-sm font-semibold text-rm-ink [overflow-wrap:anywhere]">
              {classification.research_subdomain}
            </p>
          </div>

          <div className="rm-surface-muted rounded-lg border p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-rm-muted">
              Research Type
            </p>
            <p className="mt-1 text-sm font-semibold text-rm-ink [overflow-wrap:anywhere]">
              {classification.research_type}
            </p>
          </div>
        </div>

        <div className="rm-surface-muted mt-4 rounded-lg border p-4">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-rm-ink">
            <Target className="h-3.5 w-3.5 text-rm-cyan" />
            <span>Recommended Search Focus</span>
          </div>
          <p className="mt-1.5 text-sm leading-relaxed text-rm-ink-soft [overflow-wrap:anywhere]">
            {classification.recommended_search_focus}
          </p>
        </div>
      </div>

      {/* B. Extracted Keywords & C. Research Objectives */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rm-surface rounded-xl border p-4 sm:p-6">
          <div className="mb-4 flex items-center gap-2">
            <Tag className="h-4 w-4 text-rm-cyan" />
            <h3 className="text-base font-semibold text-rm-ink">
              Extracted Keywords &amp; Concepts
            </h3>
          </div>

          <div className="space-y-4">
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-rm-muted">
                Main Research Keywords
              </p>
              <div className="flex flex-wrap gap-2">
                {(classification.main_research_keywords || []).map((keyword) => (
                  <span
                    key={keyword}
                    className="rounded-full border border-rm-line-strong bg-rm-cyan-soft px-3 py-1 text-xs font-medium text-rm-cyan"
                  >
                    {keyword}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-rm-muted">
                Related Concepts
              </p>
              <div className="flex flex-wrap gap-2">
                {(classification.related_concepts || []).map((concept) => (
                  <span
                    key={concept}
                    className="rm-chip rounded-full px-3 py-1 text-xs font-medium"
                  >
                    {concept}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="rm-surface rounded-xl border p-4 sm:p-6">
          <div className="mb-4 flex items-center gap-2">
            <ListChecks className="h-4 w-4 text-rm-cyan" />
            <h3 className="text-base font-semibold text-rm-ink">Research Objectives</h3>
          </div>

          <ol className="space-y-2.5">
            {(classification.research_objectives || []).map((objective, idx) => (
              <li
                key={`${idx}-${objective}`}
                className="rm-surface-muted flex items-start gap-3 rounded-lg border p-3 text-sm text-rm-ink-soft"
              >
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-rm-cyan text-[11px] font-semibold text-rm-cyan-ink">
                  {idx + 1}
                </span>
                <span className="min-w-0 leading-relaxed [overflow-wrap:anywhere]">{objective}</span>
              </li>
            ))}
          </ol>
        </div>
      </div>

      {input?.research_topic && (
        <details className="rm-surface-muted rounded-xl border p-4">
          <summary className="flex min-h-11 cursor-pointer items-center gap-2 text-sm font-semibold text-rm-ink">
            <GitCompareArrows className="h-4 w-4 text-rm-cyan" />
            Compare Basic, Structured, and Optimized prompts
          </summary>
          <div className="mt-3 space-y-3">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs leading-relaxed text-rm-muted">
                Runs each existing prompt against this research brief. This makes three
                separate classification requests and does not change the saved report.
              </p>
              <button
                type="button"
                onClick={comparePromptVersions}
                disabled={isComparingPrompts}
                className="rm-button-primary inline-flex min-h-11 shrink-0 items-center justify-center gap-2 rounded-lg px-3 text-xs font-semibold disabled:cursor-wait disabled:opacity-70"
              >
                {isComparingPrompts ? (
                  <>
                    <LoaderCircle className="h-4 w-4 animate-spin" />
                    Comparing {promptComparisons.length}/3
                  </>
                ) : (
                  'Run prompt comparison'
                )}
              </button>
            </div>

            {promptComparisonError && (
              <p className="rm-alert rounded-lg border p-3 text-sm" role="alert">
                {promptComparisonError}
              </p>
            )}

            {promptComparisons.length > 0 && (
              <div
                className="grid gap-3 lg:grid-cols-3"
                aria-live="polite"
                aria-label="Prompt comparison results"
              >
                {promptComparisons.map((result) => (
                  <article
                    key={result.prompt_version}
                    className="rm-surface min-w-0 rounded-lg border p-3"
                  >
                    <h4 className="text-sm font-semibold text-rm-ink">
                      {result.prompt_label || result.prompt_version}
                    </h4>
                    <p className="mt-1 text-[11px] leading-relaxed text-rm-muted">
                      {result.prompt_strategy}
                    </p>
                    <dl className="mt-3 space-y-2 text-xs">
                      <div>
                        <dt className="font-semibold text-rm-muted">Domain</dt>
                        <dd className="mt-0.5 text-rm-ink-soft [overflow-wrap:anywhere]">
                          {result.research_domain} · {result.research_subdomain}
                        </dd>
                      </div>
                      <div>
                        <dt className="font-semibold text-rm-muted">Research type</dt>
                        <dd className="mt-0.5 text-rm-ink-soft">{result.research_type}</dd>
                      </div>
                      <div>
                        <dt className="font-semibold text-rm-muted">Complexity</dt>
                        <dd className="mt-0.5 text-rm-ink-soft">
                          {result.research_complexity}
                        </dd>
                      </div>
                      <div>
                        <dt className="font-semibold text-rm-muted">Objectives</dt>
                        <dd>
                          <ul className="mt-1 list-inside list-disc space-y-1 text-rm-ink-soft">
                            {(result.research_objectives || []).map((objective) => (
                              <li key={objective} className="[overflow-wrap:anywhere]">
                                {objective}
                              </li>
                            ))}
                          </ul>
                        </dd>
                      </div>
                      <div>
                        <dt className="font-semibold text-rm-muted">Keywords</dt>
                        <dd className="mt-1 flex flex-wrap gap-1">
                          {(result.main_research_keywords || []).map((keyword) => (
                            <span
                              key={keyword}
                              className="rm-chip rounded-full px-2 py-1 text-[10px]"
                            >
                              {keyword}
                            </span>
                          ))}
                        </dd>
                      </div>
                    </dl>
                  </article>
                ))}
              </div>
            )}
          </div>
        </details>
      )}
    </section>
  )
}
