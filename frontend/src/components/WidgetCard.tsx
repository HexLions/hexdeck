import { AlertTriangle, ArrowRightLeft, ExternalLink, Proportions, RefreshCw, Settings2, Trash2, Wrench } from 'lucide-react'
import { Fragment, lazy, Suspense, useEffect, useLayoutEffect, useRef, useState, type MouseEvent, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'

import { momentOf } from '../lib/chronicle'
import { SIZE_PRESETS, type SizePreset } from '../lib/layout'
import { maintenanceTarget } from '../lib/maintenance'
import { safeUrl } from '../lib/safeUrl'

import { tLabel } from '../i18n/texts'
import type { Action, WidgetData, WidgetView } from '../lib/types'
import { renderWidget } from './renderers'
import { ForecastLine } from './ForecastLine'
import { ServiceIcon } from './ServiceIcon'
import { useAuth } from '../stores/auth'
import { WhyLink } from './WhyLink'
import { subjectOf } from '../lib/diagnosis'

interface Props {
  widget: WidgetView
  data: WidgetData | undefined
  series?: Record<string, number[]>
  editing?: boolean
  canAct?: boolean
  canEdit?: boolean
  onAction?: (action: Action) => void
  onRefresh?: () => void
  onSettings?: () => void
  onRemove?: () => void
  /** Put the card to one of four sizes; offered while editing. */
  onResize?: (preset: SizePreset) => void
  /** The pages a card may be moved or copied to, and the move itself; offered while editing. */
  moveTargets?: MoveTarget[]
  onMove?: (pageId: number, copy?: boolean) => void
}

export interface MoveTarget {
  id: number
  label: string
  /** The page the card is on: a copy may land here, a move may not. */
  here?: boolean
}

/** The other pages, of this board and of the boards one may edit, behind one button; a copy may also stay on this page. */
function MoveMenu({ targets, onMove }: { targets: MoveTarget[]; onMove: (pageId: number, copy?: boolean) => void }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const [anchor, setAnchor] = useState<HTMLButtonElement | null>(null)
  return (
    <span className="relative">
      <button ref={setAnchor} className="btn btn-icon h-6 w-6 btn-flat" onClick={() => setOpen((value) => !value)} aria-label={t('widget.move')} title={t('widget.move')} aria-expanded={open} aria-haspopup="menu">
        <ArrowRightLeft size={13} />
      </button>
      <CardMenu anchor={anchor} open={open} onClose={() => setOpen(false)} className="flex max-h-56 w-56 flex-col overflow-auto p-1">
          {[false, true].map((copy) => {
            const shown = copy ? targets : targets.filter((target) => !target.here)
            if (!shown.length) return null
            return (
              <Fragment key={String(copy)}>
                <span className="px-2 py-1 text-[10px] uppercase tracking-wide text-faint">{t(copy ? 'widget.copyTo' : 'widget.moveTo')}</span>
                {shown.map((target) => (
                  <button
                    key={target.id}
                    role="menuitem"
                    className="rounded px-2 py-1 text-left text-xs text-muted hover:bg-surface-hover hover:text-ink"
                    onClick={() => {
                      setOpen(false)
                      onMove(target.id, copy)
                    }}
                  >
                    {target.here ? t('widget.copyHere') : target.label}
                  </button>
                ))}
              </Fragment>
            )
          })}
      </CardMenu>
    </span>
  )
}

/**
 * A small menu under one of the card's buttons.
 *
 * ⚠️ Drawn on the body, not inside the card. The grid puts every card in a
 * transformed, clipped box, so a menu that hung under the button was cut at
 * the card's edge and a fixed one was placed against the card instead of the
 * window. The portal escapes both; the place is measured from the button.
 */
function CardMenu({ anchor, open, onClose, className, children }: { anchor: HTMLElement | null; open: boolean; onClose: () => void; className: string; children: ReactNode }) {
  const box = useRef<HTMLSpanElement>(null)
  const [at, setAt] = useState<{ top: number; right: number }>({ top: 0, right: 0 })
  useLayoutEffect(() => {
    if (!open || !anchor) return
    const rect = anchor.getBoundingClientRect()
    setAt({ top: rect.bottom + 4, right: Math.max(8, window.innerWidth - rect.right) })
  }, [open, anchor])
  useEffect(() => {
    if (!open) return
    const onDown = (event: globalThis.MouseEvent) => {
      const target = event.target as Node
      if (!box.current?.contains(target) && !anchor?.contains(target)) onClose()
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('mousedown', onDown)
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('mousedown', onDown)
      window.removeEventListener('keydown', onKey)
    }
  }, [open, anchor, onClose])
  if (!open) return null
  return createPortal(
    <span ref={box} role="menu" className={`glass-strong fixed z-50 rounded-lg shadow-xl ${className}`} style={{ top: at.top, right: at.right }}>
      {children}
    </span>,
    document.body,
  )
}

/** S, M, L, XL behind one button, so a card is sized without dragging its corner. */
function SizeMenu({ onResize }: { onResize: (preset: SizePreset) => void }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const [anchor, setAnchor] = useState<HTMLButtonElement | null>(null)
  return (
    <span className="relative">
      <button ref={setAnchor} className="btn btn-icon h-6 w-6 btn-flat" onClick={() => setOpen((value) => !value)} aria-label={t('widget.size')} title={t('widget.size')} aria-expanded={open} aria-haspopup="menu">
        <Proportions size={13} />
      </button>
      <CardMenu anchor={anchor} open={open} onClose={() => setOpen(false)} className="flex gap-0.5 p-0.5">
          {SIZE_PRESETS.map((preset) => (
            <button
              key={preset}
              role="menuitem"
              className="btn btn-flat h-6 min-w-7 px-1.5 text-[11px] font-semibold"
              aria-label={t(`widget.sizes.${preset}`)}
              onClick={() => {
                setOpen(false)
                onResize(preset)
              }}
            >
              {preset}
            </button>
          ))}
      </CardMenu>
    </span>
  )
}

const INTERACTIVE = 'a, button, input, select, textarea, [role="button"], .no-click'

/** The maintenance dialog loads when an administrator opens it, not with every board. */
const MaintenanceDialog = lazy(() => import('./MaintenanceDialog').then((module) => ({ default: module.MaintenanceDialog })))

/** The frame every widget shares: header, floating controls, body, error strip. */
export function WidgetCard({ widget, data, series, editing, canAct, canEdit, onAction, onRefresh, onSettings, onRemove, onResize, moveTargets, onMove }: Props) {
  const { t, i18n } = useTranslation()
  // A failed fetch is an error state of its own: red, with the server's reason.
  // The server names the reason by code; other languages translate the code,
  // English shows the server's own sentence with its specifics.
  // A card that keeps its last state while its service cannot be reached (``meta.offline``, a checklist on a
  // kitchen wall) says so itself, in a quiet line; the red cover would hide the very list it keeps.
  const failed = Boolean(data?.error) && data?.meta?.offline !== true
  // With findings switched off, the card keeps its numbers and drops the alarm:
  // a Findings card next to it says what is wrong, once instead of on every card.
  // ⚠️ Switched on, not switched off. A card that shouts by default
  // means a board full of colour nobody reads any more; a card that is
  // quiet until asked means the colour still means something. Cards made
  // before this carry the old answer, written down by migration 8.
  // The attention card is the exception: saying what is yellow and red is all it is for.
  const showFindings = widget.options?.show_findings === true || widget.kind === 'core.problems'
  const reported = data?.status ?? 'unknown'
  // A card that keeps its last state while its service is away (``meta.offline``) is yellow, as its line says:
  // the list on it is still right as of then, and a red one would call it broken.
  const offline = Boolean(data?.error) && data?.meta?.offline === true
  const status = failed ? 'bad' : offline ? 'warn' : !showFindings && (reported === 'warn' || reported === 'bad') ? 'ok' : reported
  const errorCode = String(data?.meta?.code ?? '')
  const errorText = failed ? (i18n.language.split('-')[0] === 'en' ? String(data?.error) : t(`errors.widget.${errorCode}`, { defaultValue: String(data?.error) })) : ''
  // ⚠️ data?.link comes from the service, not from the operator. A
  // javascript: address here would run as part of HexDeck.
  const link = safeUrl(widget.link || data?.link || widget.service_link) || undefined
  // Clocks and app tiles draw themselves without a header; the player's cover runs to the edge.
  // ⚠️ A group too: its own header carries the title, the fold and the count,
  // and with the card's above it the title stood on the board twice.
  const bare = ['app', 'clock', 'button', 'image', 'player', 'heading', 'group'].includes(widget.renderer)
  // ⚠️ A heading has no ground at all: it stands between the cards rather
  // than among them, so it keeps neither the glass nor the status dot.
  const plain = widget.renderer === 'heading'
  // With a link, the whole card is the link; app tiles are anchors already.
  // ⚠️ Not the player: every gap between its buttons would open the media
  // server in a new tab, which is not what a miss next to "pause" should do.
  const clickable = Boolean(link) && !editing && widget.renderer !== 'app' && widget.renderer !== 'player'
  // The dot says what it means: the state in words, and the reason when the
  // service gives one (Nexview names its findings, for example).
  const urgent = Array.isArray(data?.meta?.urgent) ? (data?.meta?.urgent as unknown[]).map(String) : []
  const reasons = (showFindings || failed ? [errorText, data?.meta?.status_reason ? String(data.meta.status_reason) : '', ...urgent] : [errorText]).filter(Boolean).map((text) => tLabel(text))
  // What it hangs on that is down, first: that is the reason to look at.
  if (data?.cause) reasons.unshift(t('dependencies.because', { name: data.cause }))
  // Since when, from the chronicle also after a restart.
  const since = (status === 'warn' || status === 'bad') && typeof data?.since === 'number' ? t('attention.since', { when: momentOf(data.since, i18n.language, t) }) : ''
  const statusTitle = [t(`status.${status}`), ...reasons, since].filter(Boolean).join(' · ')

  // Maintenance: an administrator sets it from the card; everyone sees until when.
  const admin = useAuth((state) => state.user?.role === 'admin')
  const [maintaining, setMaintaining] = useState(false)
  const mayMaintain = admin && maintenanceTarget(widget) != null
  const away = widget.maintenance ?? null
  const awayLabel = away ? t('maintenance.chip', { time: new Date(away.until).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' }) }) : ''
  const awayChip = away ? (
    mayMaintain ? (
      <button type="button" className="nd-away max-w-[50%]" onClick={() => setMaintaining(true)} title={awayLabel} aria-label={awayLabel} data-testid="card-maintenance">
        <Wrench size={10} aria-hidden="true" />
        {/* A narrow card keeps its title; the wrench alone says it, the words are in the tooltip. */}
        <span className="truncate hidden @min-[300px]:inline">{awayLabel}</span>
      </button>
    ) : (
      <span className="nd-away max-w-[50%]" title={awayLabel} aria-label={awayLabel} role="img" data-testid="card-maintenance">
        <Wrench size={10} aria-hidden="true" />
        <span className="truncate hidden @min-[300px]:inline">{awayLabel}</span>
      </span>
    )
  ) : null

  const open = (event: MouseEvent<HTMLElement>) => {
    if (!clickable || !link) return
    const target = event.target as HTMLElement
    if (target.closest(INTERACTIVE)) return
    if (window.getSelection()?.toString()) return
    window.open(link, '_blank', 'noopener,noreferrer')
  }

  const controls = (
    <>
      {onRefresh && !editing && (
        <button className="btn btn-icon h-6 w-6 btn-flat" onClick={onRefresh} aria-label={t('widget.refreshNow')} title={t('widget.refreshNow')}>
          <RefreshCw size={13} />
        </button>
      )}
      {mayMaintain && !editing && !away && (
        <button className="btn btn-icon h-6 w-6 btn-flat" onClick={() => setMaintaining(true)} aria-label={t('maintenance.button')} title={t('maintenance.button')}>
          <Wrench size={13} />
        </button>
      )}
      {link && !editing && (
        <a className="btn btn-icon h-6 w-6 btn-flat" href={link} target="_blank" rel="noopener noreferrer" aria-label={t('widget.openLink')} title={t('widget.openLink')}>
          <ExternalLink size={13} />
        </a>
      )}
      {editing && onResize && <SizeMenu onResize={onResize} />}
      {editing && onMove && moveTargets && moveTargets.length > 0 && <MoveMenu targets={moveTargets} onMove={onMove} />}
      {editing && onSettings && (
        <button className="btn btn-icon h-6 w-6 btn-flat" onClick={onSettings} aria-label={t('widget.settings')} title={t('widget.settings')}>
          <Settings2 size={13} />
        </button>
      )}
      {editing && onRemove && (
        <button className="btn btn-icon h-6 w-6 btn-flat btn-danger" onClick={onRemove} aria-label={t('widget.remove.title')} title={t('widget.remove.title')}>
          <Trash2 size={13} />
        </button>
      )}
    </>
  )
  const showControls = editing ? Boolean(onSettings || onRemove || onResize || onMove) : Boolean(onRefresh || link || (mayMaintain && !away))

  return (
    <>
    <section
      className={`card glass ${plain ? 'card-plain' : ''} ${editing ? 'is-editing' : ''} ${clickable ? 'has-link' : ''} ${failed ? 'has-error' : ''}`}
      data-status={status}
      data-widget={widget.id}
      aria-label={widget.title || widget.kind}
      onClick={clickable ? open : undefined}
    >
      {!bare && (
        <header className="flex items-center gap-2 px-3 pt-2.5 pb-1 min-h-9">
          <ServiceIcon icon={widget.icon} size={18} />
          <h3 className="text-[13px] font-medium truncate flex-1 text-ink/90" title={widget.title}>
            {widget.title}
          </h3>
          {awayChip}
          {/* Why yellow or red, right on the card; the veil already says it for failures. */}
          {!failed && (status === 'warn' || status === 'bad') && (reasons.length > 0 || since) && (
            <span className={`hidden @min-[300px]:inline text-[10px] truncate max-w-[45%] ${status === 'bad' ? 'text-bad' : 'text-warn'}`} title={statusTitle} data-testid="card-reason">
              {[reasons[0], since].filter(Boolean).join(' · ')}
            </span>
          )}
          {/* From the reason to the page that says why, for administrators. */}
          {!failed && (status === 'warn' || status === 'bad') ? <WhyLink subject={subjectOf(widget)} name={widget.title || widget.kind} className="hidden @min-[300px]:inline" /> : null}
          {/* In the head, beside the dot and the beta mark rather than over them. */}
          {showControls && <div className="card-controls in-head">{controls}</div>}
          <span className="dot" data-status={status} role="img" aria-label={statusTitle} title={statusTitle} />
          {widget.beta && (
            <span className="chip !py-0 text-[10px] cursor-help hidden @min-[240px]:inline-flex" title={t('widget.betaHelp')}>
              beta
            </span>
          )}
        </header>
      )}
      {/* A card without a head: the controls float over the corner, always while editing, on hover otherwise. */}
      {showControls && bare && <div className="card-controls glass">{controls}</div>}
      {bare && awayChip ? <div className="nd-away-corner">{awayChip}</div> : null}
      <div className="flex-1 min-h-0 flex flex-col">
        {renderWidget({ widget, data, series, canAct, canEdit, onAction, link, editing })}
        {!bare && !failed && data?.forecast ? <ForecastLine forecast={data.forecast} /> : null}
      </div>
      {/* The failure lies over the body: the layout underneath stays as it is, the
          last good values show through, and the red is impossible to miss. */}
      {failed && (
        <div className={`card-error ${bare ? 'inset-0' : 'inset-x-0 bottom-0 top-9'}`} title={String(data?.meta?.hint ?? '')} data-testid="card-error">
          <AlertTriangle size={22} className="text-bad flex-none" aria-hidden="true" />
          <p className="text-[12px] font-medium text-bad leading-snug line-clamp-3">{errorText}</p>
          {data?.cause ? <p className="text-[11px] text-ink/80" data-testid="card-cause">{t('dependencies.because', { name: data.cause })}</p> : null}
          <WhyLink subject={subjectOf(widget)} name={widget.title || widget.kind} />
          {data?.meta?.stale_since ? <p className="text-[10px] text-muted">{t('card.staleData')}</p> : null}
        </div>
      )}
    </section>
    {/* Beside the card, not in it: a click in the dialog must not reach the card's own link. */}
    {maintaining ? <Suspense fallback={null}><MaintenanceDialog widget={widget} open onClose={() => setMaintaining(false)} /></Suspense> : null}
    </>
  )
}

export function CardBody({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`flex-1 min-h-0 px-3 pb-3 ${className}`}>{children}</div>
}
