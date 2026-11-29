/**
 * The renderers: one small component per data shape. Every adapter maps its
 * service onto one of these, which keeps thirty integrations drawable with
 * fifteen components.
 *
 * Labels arrive from the adapters in English and are translated by wording
 * (``tLabel``); the renderers' own words are translation keys.
 */
import {
  CalendarClock,
  Cloud,
  CloudDrizzle,
  CloudFog,
  CloudLightning,
  CloudRain,
  CloudSnow,
  CloudSun,
  Download,
  ExternalLink,
  Moon,
  Pause,
  Play,
  RotateCw,
  Search,
  Square,
  Sun,
  type LucideProps,
} from 'lucide-react'
import { lazy, Suspense, useEffect, useMemo, useRef, useState, type ComponentType, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import type { TFunction } from 'i18next'

import { fileUrl, get, mediaUrl, patch, post } from '../api/client'
import { addItem, addMilestone, createProject, deleteItem, listProjects, orderItems, patchItem, patchMilestone, type ProjectView } from '../api/projects'
import { tLabel } from '../i18n/texts'
import { curveColour } from '../lib/curveColour'
import { formatValue, timeAgo } from '../lib/format'
import { safeUrl } from '../lib/safeUrl'
import type { Action, Saveable, Secondary, Status, WidgetData, WidgetView } from '../lib/types'
import { AskCard } from './AskCard'
import { ButtonCard } from './ButtonCard'
import { ChartHover } from './ChartHover'
import { GroupCard, TabsCard } from './GroupCards'
import { TimelineHover } from './TimelineHover'
import { HeadingCard } from './HeadingCard'
import { TopologyCard } from './TopologyCard'
import { FlowCard } from './FlowCard'
import { HeatmapCard } from './HeatmapCard'
import { CameraCard } from './CameraCard'
import { ImageCard } from './ImageCard'
import { SearchCard } from './SearchCard'
import { WolCard } from './WolCard'
import { LucideByName, ServiceIcon } from './ServiceIcon'
import { Sparkline } from './Sparkline'

export interface RenderProps {
  widget: WidgetView
  data: WidgetData | undefined
  series?: Record<string, number[]>
  canAct?: boolean
  /** Whether the viewer may change the board, for cards that write into their own settings. */
  canEdit?: boolean
  onAction?: (action: Action) => void
  link?: string
  editing?: boolean
}

/** The music player loads only when a player card is on the board: it is the biggest card there is. */
const LazyPlayerCard = lazy(() => import('./player/PlayerCard'))

function PlayerCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyPlayerCard {...props} />
    </Suspense>
  )
}

/** The countdown and the timer count in the browser and load only when a board has one. */
const LazyCountdownCard = lazy(() => import('./TimeCards').then((module) => ({ default: module.CountdownCard })))
const LazyTimerCard = lazy(() => import('./TimeCards').then((module) => ({ default: module.TimerCard })))

function CountdownCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyCountdownCard {...props} />
    </Suspense>
  )
}

function TimerCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyTimerCard {...props} />
    </Suspense>
  )
}

/** Key figures draw the number cards they hold; loaded only when a board has them. */
const LazyFiguresCard = lazy(() => import('./FiguresCard').then((module) => ({ default: module.FiguresCard })))

function FiguresCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyFiguresCard {...props} />
    </Suspense>
  )
}

/** The attention card measures its rows and opens a list; loaded only when a board has one. */
const LazyAttentionCard = lazy(() => import('./AttentionCard').then((module) => ({ default: module.AttentionCard })))

function AttentionCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyAttentionCard {...props} />
    </Suspense>
  )
}

/** A checklist or pinned notes (nexnotes); loaded only when a board has one. */
const LazyChecklistCard = lazy(() => import('./ChecklistCard').then((module) => ({ default: module.ChecklistCard })))

function ChecklistCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyChecklistCard {...props} />
    </Suspense>
  )
}

/** The chronicle's two cards load only when a board has one. */
const LazyChronicleCard = lazy(() => import('./ChronicleCards').then((module) => ({ default: module.ChronicleCard })))
const LazyReportCard = lazy(() => import('./ChronicleCards').then((module) => ({ default: module.ReportCard })))

function ChronicleCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyChronicleCard {...props} />
    </Suspense>
  )
}

function ReportCard(props: RenderProps) {
  return (
    <Suspense fallback={<div className="flex-1" />}>
      <LazyReportCard {...props} />
    </Suspense>
  )
}


const RENDERERS: Record<string, ComponentType<RenderProps>> = {
  value: ValueCard,
  gauge: GaugeCard,
  stats: StatsCard,
  strips: StripsCard,
  inout: InOutCard,
  heading: HeadingCard,
  flow: FlowCard,
  heatmap: HeatmapCard,
  topology: TopologyCard,
  // ⚠️ Wrapped, not named: the holders draw their cards with this very
  // file, and a module still loading would hand over its names as undefined.
  tabs: (props: RenderProps) => <TabsCard {...props} />,
  group: (props: RenderProps) => <GroupCard {...props} />,
  figures: FiguresCard,
  list: ListCard,
  nowplaying: NowPlayingCard,
  calendar: CalendarCard,
  text: TextCard,
  bookmarks: BookmarksCard,
  iframe: IframeCard,
  clock: ClockCard,
  countdown: CountdownCard,
  timer: TimerCard,
  weather: WeatherCard,
  feed: FeedCard,
  log: LogCard,
  chart: ChartCard,
  meter: MeterCard,
  segments: SegmentsCard,
  bars: BarsCard,
  timeline: TimelineCard,
  roadmap: RoadmapCard,
  project: ProjectCard,
  items: ItemsCard,
  notepad: NotepadCard,
  todo: TodoCard,
  ring: RingCard,
  app: AppTile,
  button: ButtonCard,
  image: ImageCard,
  posters: PostersCard,
  counters: CountersCard,
  camera: CameraCard,
  search: SearchCard,
  ask: AskCard,
  wol: WolCard,
  player: PlayerCard,
  attention: AttentionCard,
  checklist: ChecklistCard,
  chronicle: ChronicleCard,
  report: ReportCard,
}

export function renderWidget(props: RenderProps) {
  // A widget may ask for another drawing per option; the data says so.
  const name = typeof props.data?.meta?.renderer === 'string' ? props.data.meta.renderer : props.widget.renderer
  const Renderer = RENDERERS[name] ?? ValueCard
  return <Renderer {...props} />
}

// ---------------------------------------------------------------------------
// Shared pieces
// ---------------------------------------------------------------------------

/** A history line is worth drawing once it has a few points and moves at all. */
function worthDrawing(points: number[] | undefined): points is number[] {
  return Boolean(points && points.length >= 5 && new Set(points).size > 1)
}

/**
 * The row of small facts under a card's number.
 *
 * ⚠️ It used to wrap. On a narrow card that turned one line into three, the
 * card had no room left for its own number, and `min-h-0` let the content run
 * out of the top instead of being cut: on an iPhone the speedtest card had its
 * number, title and chips printed over each other, and Pi-hole read
 * "Queries 38," with the value sliced through. It scrolls sideways now, so a
 * card that is too narrow loses the last chip off the edge rather than its
 * own headline.
 *
 * On a card with room for a second line, three rows and up, it wraps after
 * all: the `.chips` rule in app.css asks the card's height, so a small card
 * keeps the sideways row and a large one shows every chip.
 */
function Chips({ items, series }: { items?: Secondary[]; series?: Record<string, number[]> }) {
  if (!items?.length) return null
  return (
    <div className="chips flex gap-1.5 overflow-x-auto scrollbar-none min-w-0 [&>*]:shrink-0">
      {items.slice(0, 4).map((item, index) => (
        <span className="chip" key={index}>
          {tLabel(item.label)}
          <b className="num">{formatValue(item.value, item.unit)}</b>
          {item.metric && worthDrawing(series?.[item.metric]) && (
            <span className="inline-block w-8 ml-1 -mb-0.5">
              <Sparkline values={series![item.metric]} height={10} fill={false} />
            </span>
          )}
        </span>
      ))}
    </div>
  )
}

function Empty({ children }: { children: ReactNode }) {
  return <div className="flex-1 flex items-center justify-center text-xs text-faint px-3 pb-3">{children}</div>
}

function ActionButtons({
  actions,
  onAction,
  canAct,
  compact,
}: {
  actions?: Action[] | Record<string, unknown>[]
  onAction?: RenderProps['onAction']
  canAct?: boolean
  compact?: boolean
}) {
  if (!actions?.length || !canAct || !onAction) return null
  const symbols: Record<string, ComponentType<LucideProps>> = { play: Play, square: Square, 'rotate-cw': RotateCw, pause: Pause, search: Search }
  return (
    <div className={`flex items-center gap-1 ${compact ? '' : 'mt-2'}`}>
      {(actions as Action[]).map((action) => {
        const Known = action.icon ? symbols[action.icon] : undefined
        const label = tLabel(action.label)
        return (
          <button
            key={action.id}
            className={`btn ${compact ? 'btn-icon h-6 w-6 btn-flat' : 'h-7 px-2 text-xs'} ${action.danger ? 'btn-danger' : ''}`}
            onClick={(event) => {
              event.stopPropagation()
              onAction(action)
            }}
            aria-label={label}
            title={label}
          >
            {Known ? <Known size={13} /> : action.icon ? <LucideByName name={action.icon} size={13} /> : null}
            {!compact && <span>{label}</span>}
          </button>
        )
      })}
    </div>
  )
}

/**
 * The save link that sits beside a row's buttons.
 *
 * ⚠️ An anchor, not a button, and pointing at HexDeck rather than at the
 * service. Both matter: `download` is ignored across origins, so a link
 * straight to the service opens the video in a tab instead of saving it, and
 * on a homelab the browser usually cannot reach the service at all.
 */
function SaveLink({ widgetId, file }: { widgetId: number; file: Saveable }) {
  const { t } = useTranslation()
  const label = t('card.saveFile', { name: file.name })
  return (
    <a
      className="btn btn-icon h-6 w-6 btn-flat"
      href={fileUrl(widgetId, file.path)}
      download={file.name}
      aria-label={label}
      title={label}
      onClick={(event) => event.stopPropagation()}
    >
      <Download size={13} />
    </a>
  )
}

/**
 * A bar is green only from this share up.
 *
 * ⚠️ It was 0.99, which a slice of a day crosses with fourteen minutes down:
 * once a bar stood for a whole day, a real outage stayed green. From nexdeck.
 */
const UP = 0.999

/**
 * Availability over time: one bar per slice, green up, red down, grey
 * unknown. The app tile has drawn this since the beginning; a list row may
 * bring the same `bars` now, which is what the status page is made of.
 */
export function AvailabilityBars({ bars, title, className = '' }: { bars: (number | null)[]; title?: string; className?: string }) {
  if (!bars.length) return null
  return (
    <div className={`flex gap-[2px] h-[6px] ${className}`} title={title} aria-hidden="true" data-testid="availability-bars">
      {bars.map((bar, index) => (
        <span
          key={index}
          className="flex-1 rounded-sm"
          style={{
            background: bar === null ? 'color-mix(in srgb, var(--nd-text) 8%, transparent)' : bar >= UP ? 'var(--nd-ok)' : bar > 0.5 ? 'var(--nd-warn)' : 'var(--nd-bad)',
            opacity: bar === null ? 1 : 0.85,
          }}
        />
      ))}
    </div>
  )
}

function statusOf(value: unknown): Status {
  return value === 'ok' || value === 'warn' || value === 'bad' ? value : 'unknown'
}

// ---------------------------------------------------------------------------
// Value: one big number
// ---------------------------------------------------------------------------

export function ValueCard({ data, series, onAction, canAct }: RenderProps) {
  const { t } = useTranslation()
  const primary = data?.primary
  // The declared metric, or the headline number the server keeps under 'primary' when there is none.
  const metric = Object.keys(data?.metrics ?? {})[0] ?? 'primary'
  const points = series?.[metric]
  const hasFooter = Boolean(data?.secondary?.length || data?.actions?.length)
  // A card that asks for it breaks a long text onto further lines instead of ending it in "…" (#63).
  const wrap = Boolean(data?.meta?.wrap)
  return (
    <div className="flex-1 flex flex-col min-h-0 relative">
      {worthDrawing(points) && (
        <div className="absolute inset-x-0 bottom-0 h-[55%] opacity-60" title={t('card.history')} aria-hidden="true">
          <Sparkline values={points} height={60} className="!h-full" />
        </div>
      )}
      <div className={`flex-1 flex flex-col ${wrap ? 'justify-center-safe' : 'justify-center'} px-3 min-h-0 relative`}>
        <div className={`num value-number ${wrap ? 'value-wrap leading-tight' : 'leading-none'} font-semibold tracking-tight rise`} data-wrap={wrap || undefined} key={String(primary?.value)}>
          {formatValue(primary?.value, undefined, primary?.decimals)}
          {primary?.unit && <span className="text-sm text-muted font-medium ml-1.5">{primary.unit}</span>}
        </div>
        {primary?.label && <div className="text-[11px] text-muted mt-1.5 uppercase tracking-wide">{tLabel(primary.label)}</div>}
      </div>
      {hasFooter && (
        <div className="px-3 pb-2.5 pt-1 flex items-end justify-between gap-2 relative">
          <Chips items={data?.secondary} series={series} />
          <ActionButtons actions={data?.actions} onAction={onAction} canAct={canAct} compact />
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Gauge: a dial, the way a rev counter looks
// ---------------------------------------------------------------------------

/** How far round the face a full dial goes. Not 360: it opens at the bottom. */
const SWEEP = 270

/** Where a point sits on an arc that opens downwards, 135° to 405°. */
function dialPoint(share: number, radius: number): [number, number] {
  const angle = ((135 + (share / 100) * SWEEP) * Math.PI) / 180
  return [50 + radius * Math.cos(angle), 50 + radius * Math.sin(angle)]
}

/** An SVG arc along the dial, from one share to another. */
function dialArc(from: number, to: number, radius: number): string {
  const [x1, y1] = dialPoint(from, radius)
  const [x2, y2] = dialPoint(to, radius)
  // ⚠️ Measured in degrees, not in share. The flag tells SVG which of the two
  // arcs between the points to draw, and it flips past a half turn, which on
  // a 270° face is two thirds of the way and not half. Reading it as half
  // sent every value between 50% and 67% the long way round the dial.
  const large = ((to - from) / 100) * SWEEP > 180 ? 1 : 0
  return `M ${x1} ${y1} A ${radius} ${radius} 0 ${large} 1 ${x2} ${y2}`
}

/**
 * The colour of a drawing of one number: the lines the operator drew for it
 * (``meta.level``), or else what the service said.
 *
 * ⚠️ Only the colour. The card's status stays the service's word: the
 * problems card and the red glow read that, not a line drawn for the look.
 */
function levelColour(data: WidgetData | null | undefined): string {
  const level = typeof data?.meta?.level === 'string' ? data.meta.level : data?.status
  return level === 'bad' ? 'var(--nd-bad)' : level === 'warn' ? 'var(--nd-warn)' : 'var(--nd-accent)'
}

export function GaugeCard({ data }: RenderProps) {
  const primary = data?.primary
  const dial = (data?.meta?.gauge ?? null) as { share?: number; max?: number; min?: number } | null
  // ⚠️ Two kinds of card end up here. One was turned into a dial by the
  // collector and carries its share in `meta`; the other measures a
  // percentage to begin with, and then the number *is* the share.
  const share = Math.max(
    0,
    Math.min(100, typeof dial?.share === 'number' ? dial.share : primary?.unit === '%' && typeof primary?.value === 'number' ? primary.value : 0),
  )
  const colour = levelColour(data)
  const [tipX, tipY] = dialPoint(share, 30)
  // Only where it adds something. A card that already measures a share
  // would read "18% of 100%", which is a sentence about nothing.
  const ceiling = typeof dial?.max === 'number' ? dial.max : null
  const floor = typeof dial?.min === 'number' ? dial.min : null

  return (
    <div className="flex-1 flex items-center gap-3 px-4 pb-3 min-h-0">
      <svg viewBox="0 0 100 82" className="w-[104px] h-[86px] flex-none" aria-hidden="true">
        <path d={dialArc(0, 100, 38)} fill="none" stroke="color-mix(in srgb, var(--nd-text) 10%, transparent)" strokeWidth="9" strokeLinecap="round" />
        {share > 0 && (
          <path
            d={dialArc(0, share, 38)}
            fill="none"
            stroke={colour}
            strokeWidth="9"
            strokeLinecap="round"
            style={{ transition: 'd 600ms cubic-bezier(.2,.7,.2,1)' }}
          />
        )}
        {/* The ticks are the quarters, so a glance says roughly where it sits. */}
        {[0, 25, 50, 75, 100].map((at) => {
          const [ix, iy] = dialPoint(at, 30)
          const [ox, oy] = dialPoint(at, 25.5)
          return <line key={at} x1={ix} y1={iy} x2={ox} y2={oy} stroke="color-mix(in srgb, var(--nd-text) 18%, transparent)" strokeWidth="1.5" strokeLinecap="round" />
        })}
        <line
          x1="50"
          y1="50"
          x2={tipX}
          y2={tipY}
          stroke="var(--nd-text)"
          strokeWidth="2.5"
          strokeLinecap="round"
          style={{ transition: 'x2 600ms cubic-bezier(.2,.7,.2,1), y2 600ms cubic-bezier(.2,.7,.2,1)' }}
        />
        <circle cx="50" cy="50" r="4" fill="var(--nd-bg-elev)" stroke="var(--nd-text)" strokeWidth="2.5" />
      </svg>
      <div className="min-w-0 flex-1">
        <div className="text-[11px] text-muted uppercase tracking-wide truncate">{tLabel(primary?.label)}</div>
        <div className="num text-[19px] font-semibold leading-tight mt-0.5 truncate">{formatValue(primary?.value, primary?.unit)}</div>
        <DialRange floor={floor} ceiling={ceiling} unit={primary?.unit} />
        <div className="mt-1.5">
          <Chips items={data?.secondary} />
        </div>
      </div>
    </div>
  )
}

/** What the dial or the LEDs run between: "of 48 MB/s", or "15 °C to 29 °C" once a floor is named. */
function DialRange({ floor, ceiling, unit }: { floor: number | null; ceiling: number | null; unit?: string }) {
  const { t } = useTranslation()
  if (ceiling === null) return null
  return (
    <div className="text-[10px] text-muted num">
      {floor !== null ? t('gauge.range', { min: formatValue(floor, unit), max: formatValue(ceiling, unit) }) : `${t('gauge.of')} ${formatValue(ceiling, unit)}`}
    </div>
  )
}

// ---------------------------------------------------------------------------
// LED bars: how full something is, as a row of lights (issue #39)
// ---------------------------------------------------------------------------

/** How many lights a row has: enough to read a share at a glance, few enough to tell apart. */
const LEDS = { across: 24, upright: 14 }

interface MeterMeta {
  direction?: 'across' | 'upright'
  zones?: { warn?: number; bad?: number }
  low_is_bad?: boolean
}

/**
 * The colour of one light, by where it stands in the row.
 *
 * With lines for yellow and red the row is coloured like a level meter: the
 * stretch past yellow is yellow, past red is red. Red below yellow turns it
 * round, as for free space, where the first lights are the bad ones. Without
 * lines every lit light has the card's colour.
 */
export function ledColour(position: number, meter: MeterMeta, fallback: string): string {
  const zones = meter.zones ?? {}
  if (zones.warn === undefined && zones.bad === undefined) return fallback
  if (meter.low_is_bad) {
    if (zones.bad !== undefined && position <= zones.bad) return 'var(--nd-bad)'
    if (zones.warn !== undefined && position <= zones.warn) return 'var(--nd-warn)'
    return 'var(--nd-ok)'
  }
  if (zones.bad !== undefined && position > zones.bad) return 'var(--nd-bad)'
  if (zones.warn !== undefined && position > zones.warn) return 'var(--nd-warn)'
  return 'var(--nd-ok)'
}

export function MeterCard({ data }: RenderProps) {
  const primary = data?.primary
  const dial = (data?.meta?.gauge ?? null) as { share?: number; max?: number; min?: number } | null
  const meter = (data?.meta?.meter ?? {}) as MeterMeta
  const upright = meter.direction === 'upright'
  const count = upright ? LEDS.upright : LEDS.across
  const share = Math.max(0, Math.min(100, typeof dial?.share === 'number' ? dial.share : 0))
  // A light is lit once the share reaches its middle, so 50% of 24 lights twelve.
  const lit = Math.round((share / 100) * count)
  const fallback = levelColour(data)
  const ceiling = typeof dial?.max === 'number' ? dial.max : null
  const floor = typeof dial?.min === 'number' ? dial.min : null
  const lights = Array.from({ length: count }, (_, index) => {
    // The share at the far edge of this light: where it sits in the row.
    const position = ((index + 1) / count) * 100
    const on = index < lit
    return (
      <span
        key={index}
        data-led={on ? 'on' : 'off'}
        className="rounded-[2px] transition-[background-color,opacity] duration-300"
        style={{
          flex: '1 1 0',
          background: on ? ledColour(position, meter, fallback) : 'color-mix(in srgb, var(--nd-text) 10%, transparent)',
        }}
      />
    )
  })
  const reading = (
    <div className="min-w-0">
      <div className="text-[11px] text-muted uppercase tracking-wide truncate">{tLabel(primary?.label)}</div>
      <div className="num text-[19px] font-semibold leading-tight mt-0.5 truncate">{formatValue(primary?.value ?? '', primary?.unit)}</div>
      <DialRange floor={floor} ceiling={ceiling} unit={primary?.unit} />
    </div>
  )
  if (upright) {
    return (
      <div className="flex-1 flex items-stretch gap-3 px-4 pb-3 min-h-0" data-testid="meter">
        {/* Bottom up, as a level rises. */}
        <div className="flex flex-col-reverse gap-[3px] w-5 flex-none py-0.5" role="meter" aria-valuenow={Math.round(share)} aria-valuemin={0} aria-valuemax={100} aria-label={tLabel(primary?.label)}>
          {lights}
        </div>
        <div className="min-w-0 flex-1 flex flex-col justify-center">
          {reading}
          <div className="mt-1.5">
            <Chips items={data?.secondary} />
          </div>
        </div>
      </div>
    )
  }
  return (
    <div className="flex-1 flex flex-col justify-center gap-2 px-4 pb-3 min-h-0" data-testid="meter">
      {reading}
      <div className="flex gap-[3px] h-3.5" role="meter" aria-valuenow={Math.round(share)} aria-valuemin={0} aria-valuemax={100} aria-label={tLabel(primary?.label)}>
        {lights}
      </div>
      <Chips items={data?.secondary} />
    </div>
  )
}

// ---------------------------------------------------------------------------
// Seven segments: the number as an LED display would show it (issue #39)
// ---------------------------------------------------------------------------

/** Which of the seven segments each character lights, a to g clockwise from the top, g in the middle. */
const SEGMENTS: Record<string, string> = {
  '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc',
  '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd', '-': 'g',
}

/** One digit cell: width, height and the thickness of a segment, in viewBox units. */
const CELL = { w: 12, h: 22, t: 2.6, gap: 3.2 }

/** The rectangle of each segment inside its cell. */
function segmentBox(name: string): [number, number, number, number] {
  const { w, h, t } = CELL
  const across = w - t * 1.4
  const down = h / 2 - t * 1.2
  switch (name) {
    case 'a': return [t * 0.7, 0, across, t]
    case 'g': return [t * 0.7, h / 2 - t / 2, across, t]
    case 'd': return [t * 0.7, h - t, across, t]
    case 'f': return [0, t * 0.7, t, down]
    case 'b': return [w - t, t * 0.7, t, down]
    case 'e': return [0, h / 2 + t * 0.5, t, down]
    default: return [w - t, h / 2 + t * 0.5, t, down] // c
  }
}

/**
 * The characters a number becomes on the display, and after which of them a
 * point is lit. Plain digits, no grouping: a display has no thousands
 * separator, and "1,234" in German is a decimal.
 */
export function segmentText(value: number): { chars: string[]; points: Set<number> } {
  const text = value.toLocaleString('en-US', { useGrouping: false, maximumFractionDigits: 3 })
  const chars: string[] = []
  const points = new Set<number>()
  for (const char of text) {
    if (char === '.') points.add(chars.length - 1)
    else chars.push(char)
  }
  return { chars, points }
}

export function SegmentsCard(props: RenderProps) {
  const { data } = props
  const primary = data?.primary
  const value = typeof primary?.value === 'number' ? primary.value : null
  // A word or nothing has no digits; the card draws it as a number card would.
  if (value === null) return <ValueCard {...props} />
  const { chars, points } = segmentText(value)
  const colour = levelColour(data)
  const width = chars.length * (CELL.w + CELL.gap) - CELL.gap + 2
  return (
    <div className="flex-1 flex flex-col justify-center px-4 pb-3 min-h-0" data-testid="segments">
      <div className="flex items-end gap-2 min-h-0">
        <svg
          viewBox={`-1 -1 ${width + 2} ${CELL.h + 2}`}
          className="min-w-0 max-h-[64px] w-auto h-full flex-shrink"
          style={{ aspectRatio: `${width + 2} / ${CELL.h + 2}` }}
          role="img"
          aria-label={`${formatValue(value, primary?.unit, primary?.decimals)}`}
        >
          {/* A slant, as the displays have. */}
          <g transform="skewX(-6) translate(2 0)">
            {chars.map((char, index) => {
              const on = new Set(SEGMENTS[char] ?? '')
              const x = index * (CELL.w + CELL.gap)
              return (
                <g key={index} transform={`translate(${x} 0)`}>
                  {'abcdefg'.split('').map((name) => {
                    const [sx, sy, sw, sh] = segmentBox(name)
                    return (
                      <rect
                        key={name}
                        data-segment={on.has(name) ? 'on' : 'off'}
                        x={sx}
                        y={sy}
                        width={sw}
                        height={sh}
                        rx={CELL.t / 2}
                        fill={on.has(name) ? colour : 'color-mix(in srgb, var(--nd-text) 7%, transparent)'}
                      />
                    )
                  })}
                  {points.has(index) && <circle cx={CELL.w + CELL.gap / 2} cy={CELL.h - CELL.t / 2} r={CELL.t / 1.6} fill={colour} />}
                </g>
              )
            })}
          </g>
        </svg>
        {primary?.unit && <span className="text-sm text-muted font-medium pb-0.5 flex-none">{tLabel(primary.unit)}</span>}
      </div>
      {primary?.label && <div className="text-[11px] text-muted mt-1.5 uppercase tracking-wide truncate">{tLabel(primary.label)}</div>}
      <div className="mt-1.5">
        <Chips items={data?.secondary} />
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Stats: several metrics with bars and sparklines
// ---------------------------------------------------------------------------

export function StatsCard({ data, series }: RenderProps) {
  const rows: Secondary[] = []
  if (data?.primary) rows.push({ label: data.primary.label ?? '', value: data.primary.value, unit: data.primary.unit, metric: Object.keys(data.metrics ?? {})[0] })
  rows.push(...(data?.secondary ?? []))
  return (
    <div className="flex-1 flex flex-col px-3 pb-2.5 min-h-0 scroll">
      {data?.meta?.notice ? (
        // One sentence about the card as a whole, as the list card carries it:
        // the host card says here when it is reading the container, not the
        // machine, because the numbers themselves look perfectly reasonable.
        <div className="mb-1.5 text-[11px] text-muted border-l-2 border-[var(--nd-warn,theme(colors.amber.400))] pl-2">{tLabel(String(data.meta.notice))}</div>
      ) : null}
      <div className="my-auto flex flex-col gap-1.5">
        {rows.map((row, index) => {
          const numeric = typeof row.value === 'number' ? row.value : null
          const isPercent = row.unit === '%'
          const points = row.metric ? series?.[row.metric] : undefined
          return (
            <div key={index} className="grid grid-cols-[auto_1fr_auto] items-center gap-x-3" title={row.hint || undefined}>
              {/* Labels grow with the language, values never wrap: "WAN eingehend" and "95.8 MB/s" must both fit. */}
              <div className="text-[11px] text-muted min-w-[4.6rem] max-w-[10rem] truncate" title={tLabel(row.label)}>
                {tLabel(row.label)}
              </div>
              {/* ⚠️ A percentage is a bar and nothing else, however much
                  history there is. The sparkline used to take the bar's place
                  once five samples had come in, about two minutes after a card
                  was added: sixteen pixels of filled area read as a bar at a
                  hundred per cent. Drawn over the bar instead it was worse, a
                  stretched line with an arrow head crossing the whole row. A
                  row that is not a percentage has no bar to draw and keeps the
                  sparkline; the value card draws the same history in full. */}
              <div className="min-w-0">
                {isPercent && numeric !== null ? (
                  <div className="bar" data-status={numeric >= 90 ? 'bad' : numeric >= 75 ? 'warn' : 'ok'}>
                    <i style={{ width: `${Math.min(100, numeric)}%` }} />
                  </div>
                ) : worthDrawing(points) ? (
                  <Sparkline values={points} height={16} />
                ) : (
                  <div className="bar">
                    <i style={{ width: 0 }} />
                  </div>
                )}
              </div>
              <div className="num text-[13px] font-semibold text-right whitespace-nowrap min-w-[3.5rem]" title={row.text ? formatValue(row.value, row.unit) : undefined}>{row.text ?? formatValue(row.value, row.unit)}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Strips: the same rows, one wide strip of availability each
// ---------------------------------------------------------------------------

/**
 * One service's window of availability, wide enough to read across a room.
 * Taken from upstream, which added it for its own status page.
 */
function Strip({ bars, label }: { bars: (number | null)[]; label: string }) {
  return (
    <div className="flex gap-[2px] h-5 min-w-0" role="img" aria-label={label} data-testid="strip">
      {bars.map((bar, index) => (
        <span
          key={index}
          className="flex-1 rounded-[2px] bar-in"
          style={{
            background:
              bar === null
                ? 'color-mix(in srgb, var(--nd-text) 8%, transparent)'
                : bar >= UP
                  ? 'var(--nd-ok)'
                  : bar > 0.5
                    ? 'var(--nd-warn)'
                    : 'var(--nd-bad)',
            opacity: bar === null ? 1 : 0.85,
            animationDelay: `${index * 10}ms`,
          }}
        />
      ))}
    </div>
  )
}

/**
 * A list whose rows carry availability bars, drawn as one strip per row rather
 * than as rows with a small strip in them: what a wall shows best.
 *
 * ⚠️ Asked for by the card's data (`meta.renderer`), not by its renderer, so
 * the same card can be rows on a desk and strips on a wall.
 */
export function StripsCard({ data }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  if (!items.length) return <Empty>{data?.meta?.empty ? tLabel(String(data.meta.empty)) : t('card.nothing')}</Empty>
  const span = t(`card.bars.${String(data?.meta?.bars || '24h')}`, { defaultValue: t('card.bars.24h') })
  return (
    <ul className="flex-1 min-h-0 scroll px-3 pb-2.5 flex flex-col gap-2 justify-center" data-testid="strips">
      {items.map((item, index) => {
        const bars = Array.isArray(item.bars) ? (item.bars as (number | null)[]) : []
        const name = String(item.title ?? '')
        return (
          <li
            key={String(item.id ?? index)}
            className="grid grid-cols-[minmax(4.5rem,9rem)_1fr_auto] items-center gap-3"
            title={item.subtitle ? tLabel(String(item.subtitle)) : undefined}
          >
            <span className="flex items-center gap-2 min-w-0">
              <span className="dot" data-status={statusOf(item.status)} />
              <span className="text-[13px] truncate">{name}</span>
            </span>
            <Strip bars={bars} label={`${name}: ${span}`} />
            <span className="num text-[12px] text-muted text-right min-w-[3.2rem]">
              {item.value !== undefined && item.value !== '' ? formatValue(item.value as number | string, String(item.unit ?? '')) : ''}
            </span>
          </li>
        )
      })}
    </ul>
  )
}

// ---------------------------------------------------------------------------
// In and out: two lines mirrored on one axis
// ---------------------------------------------------------------------------

/** Half of the mirrored chart: a line and the area under it, up or down. */
function half(points: number[], width: number, mid: number, room: number, downward: boolean): { line: string; area: string } {
  const top = Math.max(...points, 0) || 1
  const step = points.length > 1 ? width / (points.length - 1) : width
  const place = (value: number, index: number) => {
    const reach = (Math.max(0, value) / top) * room
    return [index * step, downward ? mid + reach : mid - reach] as const
  }
  const line = points.map((value, index) => {
    const [x, y] = place(value, index)
    return `${index ? 'L' : 'M'}${x.toFixed(2)},${y.toFixed(2)}`
  }).join(' ')
  return { line, area: `${line} L${width},${mid} L0,${mid} Z` }
}

/**
 * One line going in above the axis and one going out below it: what a router
 * or a download client is about, in one picture instead of two lines that
 * cross because they live on scales a hundred times apart.
 *
 * ⚠️ Which two metrics they are comes from the card's data (`meta.inout`); the
 * server decides, because it knows which pairs really are traffic.
 */
export function InOutCard({ data, series }: RenderProps) {
  const { t } = useTranslation()
  const [inside, outside] = (Array.isArray(data?.meta?.inout) ? data.meta.inout : []) as string[]
  const down = (inside && series?.[inside]) || []
  const up = (outside && series?.[outside]) || []
  // ⚠️ By the metric a row names, or else by its label: a FRITZ!Box writes
  // "Down" and "Up" without saying which metric they are, and its two chips
  // came out as "down –" and "up –" under a drawing that knew both numbers.
  const rows = [data?.primary, ...(data?.secondary ?? [])].filter(Boolean) as Secondary[]
  const row = (metric: string) =>
    rows.find((one) => 'metric' in one && one.metric === metric) ?? rows.find((one) => String(one.label ?? '').toLowerCase() === metric.toLowerCase())
  const width = 100
  const height = 60
  const mid = height * 0.58
  const drawn = down.length > 1 && up.length > 1
  const top = drawn ? half(down, width, mid, mid - 2, false) : null
  const bottom = drawn ? half(up, width, mid, height - mid - 2, true) : null
  return (
    <div className="flex-1 flex flex-col min-h-0 px-3 pb-2.5">
      <div className="relative flex-1 min-h-[40px]" title={t('card.history')}>
        {top && bottom ? (
          <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" className="nd-reveal absolute inset-0 w-full h-full" aria-hidden="true" data-testid="inout">
            <defs>
              <linearGradient id="nd-in" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="var(--nd-accent)" stopOpacity="0.45" />
                <stop offset="1" stopColor="var(--nd-accent)" stopOpacity="0" />
              </linearGradient>
              <linearGradient id="nd-out" x1="0" y1="1" x2="0" y2="0">
                <stop offset="0" stopColor="#818cf8" stopOpacity="0.45" />
                <stop offset="1" stopColor="#818cf8" stopOpacity="0" />
              </linearGradient>
            </defs>
            <path d={top.area} fill="url(#nd-in)" />
            <path d={bottom.area} fill="url(#nd-out)" />
            <path d={top.line} fill="none" stroke="var(--nd-accent)" strokeWidth="1.6" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
            <path d={bottom.line} fill="none" stroke="#818cf8" strokeWidth="1.6" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
            <line x1="0" x2={width} y1={mid} y2={mid} stroke="var(--nd-border-strong)" strokeDasharray="2 3" vectorEffect="non-scaling-stroke" />
          </svg>
        ) : (
          <Empty>{t('card.collecting')}</Empty>
        )}
      </div>
      <div className="flex gap-1.5 mt-1.5 min-w-0 overflow-hidden">
        {[inside, outside].map((metric, index) => {
          const one = metric ? row(metric) : undefined
          return (
            // ⚠️ On a narrow card the label gives way and the arrow and the number
            // stay: truncating the whole chip cut the upload off in the middle of
            // its value. From nexdeck.
            <span key={metric || index} className="chip min-w-0 overflow-hidden" style={{ color: index ? '#a5b4fc' : 'var(--nd-accent)' }}>
              <span className="shrink-0">{index ? '↑' : '↓'}</span>
              <span className="truncate">{one ? tLabel(one.label) : metric}</span>
              <b className="num shrink-0">{formatValue(one?.value ?? '', one?.unit)}</b>
            </span>
          )
        })}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// List: rows with status, value, optional progress and actions
// ---------------------------------------------------------------------------

/**
 * A row's subtitle in the reader's language. A row that carries an error code
 * is translated by the code; other subtitles by wording.
 */
export function wordedSubtitle(item: Record<string, unknown>, t: (key: string, options?: Record<string, unknown>) => string, language: string): string {
  const text = String(item.subtitle ?? '')
  if (item.error_code && language.split('-')[0] !== 'en') return t(`errors.widget.${String(item.error_code)}`, { defaultValue: text })
  // The attention card names the rows of the card it stands for; each part is
  // translated on its own, a name stays a name.
  if (Array.isArray(item.findings)) {
    const parts = (item.findings as Record<string, unknown>[]).map((finding) => {
      const name = finding.worded ? tLabel(String(finding.title ?? '')) : String(finding.title ?? '')
      const said = tLabel(String(finding.subtitle ?? ''))
      return name && said ? `${name}: ${said}` : name || said
    })
    const more = Number(item.more) || 0
    if (more > 0) parts.push(t('card.problemsMore', { count: more }))
    return parts.filter(Boolean).join(' · ')
  }
  return tLabel(text)
}

/** A row's own colour as `#rrggbb`, or nothing: only that form reaches a style, whatever a service sends. */
function swatchOf(value: unknown): string {
  return typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value) ? value : ''
}

export function ListCard({ widget, data, onAction, canAct, series }: RenderProps) {
  const { t, i18n } = useTranslation()
  const items = data?.items ?? []
  if (!items.length && !data?.error) return <Empty>{data?.meta?.empty ? tLabel(String(data.meta.empty)) : t('card.nothing')}</Empty>
  const subtitleOf = (item: Record<string, unknown>): string => wordedSubtitle(item, t, i18n.language)
  // A card that asks for it breaks long titles, subtitles and values onto further lines (#63).
  const wrap = Boolean(data?.meta?.wrap)
  const cut = wrap ? 'whitespace-normal [overflow-wrap:anywhere]' : 'truncate'
  return (
    <div className="flex-1 min-h-0 flex flex-col">
      {data?.meta?.headline && data.primary ? (
        // A total above its own rows, for a list whose rows add up to one
        // number: unread mail in all mailboxes, then each mailbox.
        <div className="px-3 pb-1.5 flex items-baseline gap-2" data-testid="list-headline">
          <span className="num text-[26px] leading-none font-semibold tracking-tight">{formatValue(data.primary.value, data.primary.unit, data.primary.decimals)}</span>
          {data.primary.label ? <span className="text-[11px] text-muted uppercase tracking-wide">{tLabel(data.primary.label)}</span> : null}
        </div>
      ) : null}
      {data?.meta?.notice ? (
        // One sentence about the card as a whole, above its rows: why a list
        // has no buttons, for instance. Without it the buttons are simply
        // missing and nobody can tell whether that is a fault.
        <div className="mx-3 mb-1.5 text-[11px] text-muted border-l-2 border-[var(--nd-warn,theme(colors.amber.400))] pl-2">{tLabel(String(data.meta.notice))}</div>
      ) : null}
      <ul className="flex-1 min-h-0 scroll px-1.5 pb-1">
        {items.map((item, index) => {
          const status = statusOf(item.status)
          const progress = typeof item.progress === 'number' ? item.progress : null
          const memory = typeof item.memory_percent === 'number' ? item.memory_percent : null
          const bars = Array.isArray(item.bars) ? (item.bars as (number | null)[]) : []
          const uptime = typeof item.uptime === 'number' ? item.uptime : null
          return (
            // ⚠️ A wrapped row can be taller than the card: centred, its dot
            // and its value sat halfway down and out of sight.
            <li key={String(item.id ?? index)} className={`group/row flex ${wrap ? 'items-start [&>.dot]:mt-1.5' : 'items-center'} gap-2.5 px-1.5 py-1.5 rounded-lg hover:bg-surface-hover`}>
              {item.art ? (
                // A cover beside the row, for lists of titles: requests,
                // recently added. Small, and the dot moves onto its corner so
                // the row still says how it stands.
                // `art_shape: square` for a picture that is not a cover, such
                // as the crop of a camera detection.
                <span className={`relative shrink-0 rounded overflow-hidden bg-surface-hover ${item.art_shape === 'square' ? 'w-10 aspect-square' : 'w-8 aspect-[2/3]'}`}>
                  <img src={mediaUrl(widget.id, String(item.art))} alt="" loading="lazy" className="absolute inset-0 w-full h-full object-cover" />
                  <span className="dot absolute -right-0.5 -bottom-0.5 ring-2 ring-[var(--nd-card)]" data-status={status} />
                </span>
              ) : item.icon ? <ServiceIcon icon={String(item.icon)} size={18} /> : swatchOf(item.swatch) ? (
                // The colour of the thing itself (the filament on a spool), in place of the dot; how it stands is
                // still said by its bar. Ringed, so white filament on a white card can be seen.
                <span className="dot" data-swatch="" style={{ background: swatchOf(item.swatch), boxShadow: 'inset 0 0 0 1px color-mix(in srgb, var(--nd-text) 30%, transparent)' }} />
              ) : <span className="dot" data-status={item.emphasis ? 'accent' : status} />}
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  {/* `emphasis` marks a row that wants attention without being
                      a fault: an unread mail is not a yellow one. */}
                  <span className={`text-[13px] ${cut} ${item.emphasis ? 'font-semibold' : 'font-medium'}`}>{String(item.title ?? '')}</span>
                  {typeof item.cpu === 'number' && <span className="num text-[10px] text-muted">{item.cpu.toFixed(0)}%</span>}
                </div>
                {item.subtitle ? <div className={`text-[11px] text-muted ${cut}`}>{subtitleOf(item)}</div> : null}
                {progress !== null && (
                  <div className="bar mt-1" data-status={status}>
                    <i style={{ width: `${progress}%` }} />
                  </div>
                )}
                {memory !== null && progress === null && (
                  <div className="bar mt-1" data-status={memory > 90 ? 'bad' : 'ok'}>
                    <i style={{ width: `${memory}%`, background: 'color-mix(in srgb, var(--nd-accent) 55%, transparent)' }} />
                  </div>
                )}
                <AvailabilityBars bars={bars} className="mt-1.5" title={t(`card.bars.${String(data?.meta?.bars ?? '24h')}`, { defaultValue: t('card.bars.24h') })} />
              </div>
              {uptime !== null && <span className="num text-[11px] text-muted shrink-0" title={t('card.uptime')}>{uptime}%</span>}
              {(item.file || (item.actions && canAct)) ? (
                // ⚠️ Hidden until hovered, on most lists: a restart button on
                // every container row would be noise. A card whose rows exist
                // to be pressed says so with `actions_visible`, because on a
                // wall with a touchscreen there is no hovering and the buttons
                // would never be seen at all.
                <span className={`flex items-center gap-1 ${data?.meta?.actions_visible ? '' : 'opacity-0 group-hover/row:opacity-100 transition-opacity'}`}>
                  {/* Saving is not acting on the service, so it stays for a
                      viewer who may only look. */}
                  {item.file ? <SaveLink widgetId={widget.id} file={item.file as Saveable} /> : null}
                  <ActionButtons actions={item.actions as Action[]} onAction={onAction} canAct={canAct} compact />
                </span>
              ) : null}
              {item.value !== undefined && item.value !== '' && <span className={`num text-xs text-muted ${wrap ? 'max-w-[50%] text-right [overflow-wrap:anywhere]' : 'whitespace-nowrap'}`}>{String(item.value)}</span>}
              {/* How old the newer release is, on a row of the updates card. */}
              {typeof item.released === 'number' && (
                <span className="num text-xs text-faint whitespace-nowrap" title={t('card.released')}>{timeAgo(item.released)}</span>
              )}
              {item.url ? (
                <a href={safeUrl(item.url)} target="_blank" rel="noopener noreferrer" className="text-faint hover:text-accent" aria-label={t('card.open')}>
                  <ExternalLink size={12} />
                </a>
              ) : null}
            </li>
          )
        })}
      </ul>
      {data?.secondary?.length || data?.actions?.length ? (
        <div className="px-3 pb-2.5 pt-1 flex items-center justify-between gap-2 border-t border-line">
          <Chips items={data?.secondary} series={series} />
          <ActionButtons actions={data?.actions} onAction={onAction} canAct={canAct} compact />
        </div>
      ) : null}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Now playing: media streams
// ---------------------------------------------------------------------------

export function NowPlayingCard({ widget, data }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  if (!items.length) return <Empty>{t('card.nothingPlaying')}</Empty>
  return (
    <div className="flex-1 min-h-0 flex flex-col">
      <ul className="flex-1 min-h-0 scroll px-3 pb-2 space-y-2">
        {items.map((item, index) => {
          const progress = typeof item.progress === 'number' ? item.progress : 0
          const paused = item.state === 'paused'
          return (
            <li key={index} className="flex gap-3 items-center">
              <div
                className="w-10 h-14 rounded-md flex-none overflow-hidden bg-gradient-to-br from-accent/40 to-indigo-500/40 flex items-center justify-center text-[10px] font-semibold text-white/80"
                style={item.art ? { backgroundImage: `url(${mediaUrl(widget.id, String(item.art))})`, backgroundSize: 'cover' } : undefined}
              >
                {!item.art && String(item.title ?? '?').slice(0, 2).toUpperCase()}
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-[13px] font-medium truncate">{String(item.title ?? '')}</div>
                <div className="text-[11px] text-muted truncate">{tLabel(String(item.subtitle ?? ''))}</div>
                <div className="flex items-center gap-2 mt-1.5">
                  {paused ? <Pause size={11} className="text-warn flex-none" /> : <Play size={11} className="text-ok flex-none" />}
                  <div className="bar flex-1">
                    <i style={{ width: `${progress}%` }} />
                  </div>
                  <span className="num text-[10px] text-muted">{String(item.remaining ?? '')}</span>
                </div>
              </div>
            </li>
          )
        })}
      </ul>
      <div className="px-3 pb-2.5 pt-1 border-t border-line">
        <Chips items={data?.secondary} />
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Counters: a row of icons, each with its number
// ---------------------------------------------------------------------------

export function CountersCard({ data }: RenderProps) {
  const items = data?.items ?? []
  return (
    <div className="flex-1 flex items-center justify-around gap-3 px-4 pb-4 min-h-0" data-testid="counters">
      {items.map((item, index) => (
        <div key={index} className="flex flex-col items-center gap-2.5 min-w-0">
          <ServiceIcon icon={String(item.icon ?? 'lucide:box')} size={26} className="text-accent" />
          <div className="num text-2xl font-semibold leading-none">{formatValue(item.value as number | string | null | undefined)}</div>
          <div className="text-[10px] uppercase tracking-wider text-muted truncate max-w-full">{tLabel(String(item.label ?? ''))}</div>
        </div>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Posters: covers in a grid, newest first
// ---------------------------------------------------------------------------

export function PostersCard({ widget, data }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  if (!items.length) return <Empty>{data?.meta?.empty ? tLabel(String(data.meta.empty)) : t('card.nothing')}</Empty>
  return (
    <ul className="flex-1 min-h-0 scroll px-3 pb-3 grid gap-2 content-start" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(84px, 1fr))' }} data-testid="posters">
      {items.map((item, index) => {
        const art = mediaUrl(widget.id, item.art as string | undefined)
        return (
          <li key={String(item.id ?? index)} className="relative aspect-[2/3] rounded-lg overflow-hidden bg-gradient-to-br from-accent/30 to-indigo-500/30" title={`${String(item.title ?? '')}${item.subtitle ? ` · ${String(item.subtitle)}` : ''}`}>
            {art ? <img src={art} alt="" loading="lazy" className="absolute inset-0 w-full h-full object-cover" /> : <span className="absolute inset-0 flex items-center justify-center text-lg font-semibold text-white/70">{String(item.title ?? '?').slice(0, 2).toUpperCase()}</span>}
            <div className="absolute inset-x-0 bottom-0 px-1.5 pt-6 pb-1.5 bg-gradient-to-t from-black/85 via-black/50 to-transparent">
              <div className="text-[11px] font-medium leading-tight text-white line-clamp-2">{String(item.title ?? '')}</div>
              {item.subtitle ? <div className="text-[10px] text-white/70 truncate">{tLabel(String(item.subtitle))}</div> : null}
            </div>
          </li>
        )
      })}
    </ul>
  )
}

// ---------------------------------------------------------------------------
// Calendar: upcoming items grouped by day
// ---------------------------------------------------------------------------

export function CalendarCard({ data }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  if (!items.length) return <Empty>{t('card.nothingUpcoming')}</Empty>
  const groups = new Map<string, Record<string, unknown>[]>()
  for (const item of items) {
    const key = String(item.date ?? '')
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key)!.push(item)
  }
  return (
    <ul className="flex-1 min-h-0 scroll px-3 pb-2">
      {[...groups.entries()].map(([date, entries]) => (
        <li key={date} className="py-1">
          <div className="text-[10px] uppercase tracking-wide text-faint mb-1">{dayLabel(date, t)}</div>
          {entries.map((entry, index) => (
            <div key={index} className="flex items-center gap-2 py-1">
              <span className="dot" data-status={statusOf(entry.status)} />
              {/* The clock the entry starts at, in minutes from midnight; an
                  all-day entry has none and keeps the space for the title. */}
              {typeof entry.minute === 'number' && (
                <span className="num text-[11px] text-muted tabular-nums shrink-0">{clockOf(entry.minute)}</span>
              )}
              <span className="text-[13px] font-medium truncate flex-1">{String(entry.title ?? '')}</span>
              <span className="text-[11px] text-muted truncate max-w-[45%]">{tLabel(String(entry.subtitle ?? ''))}</span>
            </div>
          ))}
        </li>
      ))}
    </ul>
  )
}

/** Minutes from midnight as a clock: 570 is 09:30. */
function clockOf(minute: number): string {
  const safe = Math.max(0, Math.min(1439, Math.round(minute)))
  return `${String(Math.floor(safe / 60)).padStart(2, '0')}:${String(safe % 60).padStart(2, '0')}`
}

function dayLabel(date: string, t: TFunction): string {
  const today = new Date()
  const target = new Date(date + 'T00:00:00')
  const diff = Math.round((target.getTime() - new Date(today.toDateString()).getTime()) / 86400000)
  if (diff === 0) return t('card.today')
  if (diff === 1) return t('card.tomorrow')
  if (Number.isNaN(diff)) return date
  return target.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'short' })
}

// ---------------------------------------------------------------------------
// Text: markdown
// ---------------------------------------------------------------------------

/**
 * ⚠️ marked and DOMPurify are fetched when a note card is first drawn, not
 * with the app. Together they are a sizeable part of the first load, and they
 * are needed by exactly one of the 196 cards. Until then the card shows its
 * source as plain text, which is readable markdown anyway.
 *
 * The sanitiser is not optional and never becomes optional: the note is
 * written by a member and drawn as HTML in the operator's own origin. If the
 * import fails, the card falls back to text, never to unsanitised HTML.
 */
let render: ((source: string) => string) | null = null
let loading: Promise<void> | null = null

function loadMarkdown(): Promise<void> {
  loading ??= Promise.all([import('marked'), import('dompurify')]).then(([{ marked }, purify]) => {
    const clean = purify.default
    render = (source: string) => clean.sanitize(marked.parse(source, { async: false }) as string, { ADD_ATTR: ['target'] })
  })
  return loading
}

export function TextCard({ data }: RenderProps) {
  const source = String(data?.meta?.markdown ?? '')
  const [ready, setReady] = useState(render !== null)
  useEffect(() => {
    if (render !== null) return
    let alive = true
    void loadMarkdown().then(() => {
      if (alive) setReady(true)
    })
    return () => {
      alive = false
    }
  }, [])
  const html = useMemo(() => (ready && render ? render(source) : ''), [source, ready])
  if (!ready || !render) {
    return <div className="flex-1 min-h-0 scroll px-3 pb-3 text-[13px] whitespace-pre-wrap">{source}</div>
  }
  return <div className="prose-card flex-1 min-h-0 scroll px-3 pb-3 text-[13px]" dangerouslySetInnerHTML={{ __html: html }} />
}

// ---------------------------------------------------------------------------
// Bookmarks
// ---------------------------------------------------------------------------

export function BookmarksCard({ data }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  const grid = data?.meta?.layout === 'grid'
  if (!items.length) return <Empty>{t('card.noLinks')}</Empty>
  return (
    <ul className={`flex-1 min-h-0 scroll px-2 pb-2 ${grid ? 'grid grid-cols-3 gap-1 content-start' : ''}`}>
      {items.map((item, index) => (
        <li key={index}>
          <a
            href={safeUrl(item.url) || '#'}
            target="_blank"
            rel="noreferrer"
            className={`flex items-center gap-2.5 rounded-lg hover:bg-surface-hover ${grid ? 'flex-col justify-center text-center p-2' : 'px-2 py-1.5'}`}
          >
            <ServiceIcon icon={String(item.icon || 'lucide:link')} size={grid ? 24 : 18} />
            <span className="text-[13px] truncate">{String(item.title ?? '')}</span>
          </a>
        </li>
      ))}
    </ul>
  )
}

// ---------------------------------------------------------------------------
// Iframe
// ---------------------------------------------------------------------------

/** Does this address point back at HexDeck itself? */
function framesOurselves(url: string): boolean {
  try {
    return new URL(url, window.location.href).origin === window.location.origin
  } catch {
    return true
  }
}

export function IframeCard({ data, editing }: RenderProps) {
  const { t } = useTranslation()
  const url = String(data?.meta?.url ?? '')
  if (!url) return <Empty>{t('card.noUrl')}</Empty>
  // The sandbox keeps a foreign page at arm's length, but it cannot keep out a
  // page from our own address: with allow-scripts and allow-same-origin
  // together a same-origin frame reaches the app around it and can take its
  // own sandbox off. allow-same-origin has to stay, or half the services out
  // there stop working inside a frame, so the address is what gets refused.
  if (framesOurselves(url)) return <Empty>{t('card.noSelfFrame')}</Empty>
  return (
    <div className="flex-1 min-h-0 relative">
      <iframe src={url} title={t('card.embedded')} className="absolute inset-0 w-full h-full border-0 rounded-b-[var(--nd-radius)] bg-white" sandbox="allow-scripts allow-same-origin allow-forms allow-popups" loading="lazy" />
      {editing && <div className="absolute inset-0" />}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Clock
// ---------------------------------------------------------------------------

/** Hours, minutes and seconds in the clock's own zone, as fractions of a turn.
 *
 *  ⚠️ Read out of the formatted parts, not off the Date. A Date carries the
 *  browser's zone, and a clock set to another zone would draw one time and
 *  print another underneath it. */
export function handsFor(now: Date, timeZone?: string): { hour: number; minute: number; second: number } {
  let parts: Intl.DateTimeFormatPart[]
  try {
    parts = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false, timeZone }).formatToParts(now)
  } catch {
    parts = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }).formatToParts(now)
  }
  const read = (what: string) => Number(parts.find((part) => part.type === what)?.value ?? 0)
  // 24 becomes 0: en-GB with hour12 false writes midnight as 24.
  const hour = read('hour') % 12
  const minute = read('minute')
  const second = read('second')
  return {
    hour: ((hour + minute / 60) / 12) * 360,
    minute: ((minute + second / 60) / 60) * 360,
    second: (second / 60) * 360,
  }
}

/** The face with hands. Drawn, not fetched: one SVG, no library. */
function Dial({ now, timeZone, seconds, colour }: { now: Date; timeZone?: string; seconds: boolean; colour?: string }) {
  const turn = handsFor(now, timeZone)
  const ink = colour || 'var(--nd-text)'
  return (
    <svg viewBox="0 0 100 100" className="w-full h-full max-h-full" role="img" aria-label={new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit', timeZone }).format(now)}>
      <circle cx="50" cy="50" r="47" fill="none" stroke="var(--nd-border-strong)" strokeWidth="1.5" />
      {/* Twelve marks, the quarters longer. A dial without marks is a circle. */}
      {Array.from({ length: 12 }, (_, index) => {
        const long = index % 3 === 0
        return (
          <line
            key={index}
            x1="50"
            y1={long ? 8 : 10}
            x2="50"
            y2={long ? 16 : 13}
            stroke={long ? ink : 'var(--nd-text-muted)'}
            strokeWidth={long ? 2.4 : 1.2}
            strokeLinecap="round"
            transform={`rotate(${index * 30} 50 50)`}
            opacity={long ? 0.9 : 0.45}
          />
        )
      })}
      <line x1="50" y1="50" x2="50" y2="27" stroke={ink} strokeWidth="4.4" strokeLinecap="round" transform={`rotate(${turn.hour} 50 50)`} />
      <line x1="50" y1="50" x2="50" y2="16" stroke={ink} strokeWidth="2.8" strokeLinecap="round" transform={`rotate(${turn.minute} 50 50)`} />
      {seconds && (
        <line x1="50" y1="57" x2="50" y2="13" stroke="var(--nd-accent)" strokeWidth="1.2" strokeLinecap="round" transform={`rotate(${turn.second} 50 50)`} />
      )}
      <circle cx="50" cy="50" r="2.6" fill={ink} />
    </svg>
  )
}

export function ClockCard({ data }: RenderProps) {
  const [now, setNow] = useState(() => new Date())
  const seconds = Boolean(data?.meta?.seconds)
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), seconds ? 1000 : 10000)
    return () => window.clearInterval(id)
  }, [seconds])
  const timeZone = (data?.meta?.timezone as string) || undefined
  const hour12 = data?.meta?.format === '12h'
  const hands = data?.meta?.face === 'hands'
  const colour = typeof data?.meta?.colour === 'string' && data.meta.colour ? data.meta.colour : undefined
  let time: string
  let date = ''
  try {
    time = now.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit', second: seconds ? '2-digit' : undefined, hour12, timeZone })
    date = now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', timeZone })
  } catch {
    time = now.toLocaleTimeString()
  }
  const under = (
    <>
      {data?.meta?.date !== false && <div className="text-xs text-muted mt-2">{date}</div>}
      {data?.meta?.label ? <div className="text-[11px] text-faint mt-0.5 uppercase tracking-wide">{String(data.meta.label)}</div> : null}
    </>
  )
  if (hands) {
    return (
      <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-1 px-3 py-2">
        <div className="min-h-0 flex-1 aspect-square grid place-items-center">
          <Dial now={now} timeZone={timeZone} seconds={seconds} colour={colour} />
        </div>
        <div className="text-center leading-tight">{under}</div>
      </div>
    )
  }
  return (
    <div className="flex-1 flex flex-col justify-center px-4 py-3 min-h-0">
      <div className="num text-[40px] leading-none font-semibold tracking-tight" style={colour ? { color: colour } : undefined}>
        {time}
      </div>
      {under}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Weather
// ---------------------------------------------------------------------------

const CONDITION_ICONS: Record<string, ComponentType<LucideProps>> = {
  clear: Sun,
  'mostly-clear': CloudSun,
  'partly-cloudy': CloudSun,
  overcast: Cloud,
  fog: CloudFog,
  drizzle: CloudDrizzle,
  rain: CloudRain,
  showers: CloudRain,
  snow: CloudSnow,
  thunderstorm: CloudLightning,
}

export function WeatherCard({ data }: RenderProps) {
  const condition = String(data?.meta?.condition ?? 'overcast')
  const night = data?.meta?.is_day === false
  const Icon = night && condition === 'clear' ? Moon : (CONDITION_ICONS[condition] ?? Cloud)
  const days = data?.items ?? []
  return (
    <div className="flex-1 flex flex-col px-3 pb-2 min-h-0">
      <div className="flex items-center gap-3 my-auto">
        <Icon size={36} className="text-accent flex-none" strokeWidth={1.5} />
        <div className="min-w-0">
          <div className="num text-[28px] leading-none font-semibold">
            {formatValue(data?.primary?.value)}
            <span className="text-sm text-muted ml-1">{data?.primary?.unit}</span>
          </div>
          <div className="text-[11px] text-muted mt-1 capitalize truncate">
            {condition.replace('-', ' ')}
            {data?.primary?.label ? ` · ${tLabel(data.primary.label)}` : ''}
          </div>
        </div>
        {/* ⚠️ By the width of the card, not of the screen: an iPad Pro held upright is as wide
            as a laptop, and "Feels like" lay over the temperature of a narrow card (found in
            nexdeck, #27). As many chips as there is room for, none cut off at the edge; min-w-0
            so a longer label in another language scrolls instead of pushing. */}
        <div className="ml-auto min-w-0 hidden @xs/card:block @sm/card:hidden">
          <Chips items={data?.secondary?.slice(0, 1)} />
        </div>
        <div className="ml-auto min-w-0 hidden @sm/card:block">
          <Chips items={data?.secondary?.slice(0, 2)} />
        </div>
      </div>
      {days.length > 0 && (
        <div className="grid grid-flow-col auto-cols-fr gap-1 text-center leading-tight">
          {days.slice(0, 5).map((day, index) => {
            const DayIcon = CONDITION_ICONS[String(day.condition)] ?? Cloud
            return (
              <div key={index} className="text-[10px] text-muted flex flex-col items-center gap-0.5">
                <span>{new Date(String(day.date) + 'T00:00:00').toLocaleDateString(undefined, { weekday: 'short' })}</span>
                <DayIcon size={14} className="text-ink/80" />
                <span className="num whitespace-nowrap">
                  <span className="text-ink">{Math.round(Number(day.high))}°</span> {Math.round(Number(day.low))}°
                </span>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Feed
// ---------------------------------------------------------------------------

export function FeedCard({ data }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  if (!items.length) return <Empty>{t('card.noEntries')}</Empty>
  const cards = data?.meta?.style === 'cards'
  return (
    <ul className={`flex-1 min-h-0 scroll px-2 pb-2 ${cards ? 'grid grid-cols-2 gap-2 content-start' : ''}`}>
      {items.map((item, index) => (
        <li key={index}>
          <a href={safeUrl(item.url) || '#'} target="_blank" rel="noopener noreferrer" className={`block rounded-lg hover:bg-surface-hover ${cards ? 'p-2' : 'px-2 py-1.5'}`}>
            {cards && item.image ? <div className="aspect-video rounded-md bg-cover bg-center mb-2" style={{ backgroundImage: `url(${item.image})` }} /> : null}
            <div className="text-[13px] font-medium leading-snug line-clamp-2">{String(item.title ?? '')}</div>
            <div className="text-[11px] text-faint mt-0.5 truncate">
              {String(item.source ?? '')}
              {item.published ? ` · ${timeAgo(Number(item.published))}` : ''}
            </div>
          </a>
        </li>
      ))}
    </ul>
  )
}

// ---------------------------------------------------------------------------
// Log
// ---------------------------------------------------------------------------

export function LogCard({ data }: RenderProps) {
  const { t } = useTranslation()
  const lines = (data?.meta?.lines_preview as string[] | undefined) ?? []
  return (
    <pre className="flex-1 min-h-0 scroll px-3 pb-3 m-0 font-mono text-[11px] leading-[1.5] text-muted whitespace-pre-wrap">
      {lines.length ? (
        lines.map((line, index) => (
          <div key={index} className={/error|fatal/i.test(line) ? 'text-bad' : /warn/i.test(line) ? 'text-warn' : ''}>
            {line}
          </div>
        ))
      ) : (
        <span className="text-faint">{t('card.waitingLog')}</span>
      )}
    </pre>
  )
}

// ---------------------------------------------------------------------------
// Chart: a larger series with min, max and current
// ---------------------------------------------------------------------------

/**
 * ⚠️ Every metric the card records, not the first one.
 *
 * This took `Object.keys(data.metrics)[0]` and threw the rest away. UniFi's
 * console card measures `wan_down` and `wan_up`, the server stores both, and
 * the card drew one: to compare them you put two cards side by side, and then
 * they had different scales, so the comparison was wrong as well as awkward.
 * All the lines share one scale here, which is the whole point of drawing
 * them together.
 */
/**
 * The history a chart asked for, fetched for its own stretch and again every minute.
 *
 * ⚠️ Not the board's series. The browser keeps the last 120 points of every
 * metric for the sparklines, and a day arrives thinned to 240: what was drawn
 * as "a day" was its second half. A chart that names its hours asks for them.
 */
function useChartHistory(widgetId: number, hours: number | null): Record<string, [number, number][]> | null {
  const [points, setPoints] = useState<Record<string, [number, number][]> | null>(null)
  useEffect(() => {
    setPoints(null)
    if (hours === null || !(widgetId > 0)) return
    let gone = false
    const read = () => {
      get<Record<string, [number, number][]>>(`/widgets/${widgetId}/history?hours=${hours}`)
        .then((answer) => {
          if (gone || !answer || typeof answer !== 'object') return
          // The times stay: the popup names the moment under the pointer (#65).
          setPoints(Object.fromEntries(Object.entries(answer).map(([metric, rows]) => [metric, Array.isArray(rows) ? rows : []])))
        })
        // The board's own series stay on screen; a chart that cannot fetch is not an empty one.
        .catch(() => undefined)
    }
    read()
    const timer = window.setInterval(read, 60_000)
    return () => {
      gone = true
      window.clearInterval(timer)
    }
  }, [widgetId, hours])
  return points
}

/** A chart of weeks, a month or a year, fetched with its own chunk once somebody asks for one. */
const LongChart = lazy(() => import('./LongChart').then((module) => ({ default: module.LongChart })))

/** The ranges the buttons on a chart card offer, in hours; the first is the card's own when it is a day or less. */
const LONG_RANGES = [168, 720, 8760]

/**
 * The range this browser last chose for a chart card. Each viewer picks their
 * own; the card's setting is where it starts.
 */
function useChartRange(widgetId: number, configured: number | null): [number | null, (hours: number) => void] {
  const key = `nexdeck.chart.${widgetId}`
  const [chosen, setChosen] = useState<number | null>(() => {
    try {
      const stored = Number(localStorage.getItem(key))
      return stored > 0 ? stored : null
    } catch {
      return null
    }
  })
  const choose = (hours: number) => {
    setChosen(hours)
    try {
      if (hours === configured) localStorage.removeItem(key)
      else localStorage.setItem(key, String(hours))
    } catch {
      // A browser that keeps nothing still switches, until the next load.
    }
  }
  return [configured === null ? null : chosen ?? configured, choose]
}

export function ChartCard({ data, series, widget }: RenderProps) {
  const { t } = useTranslation()
  const configured = typeof data?.meta?.chart_hours === 'number' ? data.meta.chart_hours : null
  const [range, setRange] = useChartRange(widget?.id ?? 0, configured)
  const long = range !== null && range > 24
  const hours = long ? null : range
  const fetched = useChartHistory(widget?.id ?? 0, hours)
  const ranges = configured === null ? [] : [configured <= 24 ? configured : 24, ...LONG_RANGES]
  const lines = Object.keys(data?.metrics ?? {})
    .map((metric) => {
      const asked = fetched?.[metric]
      return asked
        ? { metric, points: asked.map(([, value]) => value), times: asked.map(([ts]) => ts) as number[] | null }
        : { metric, points: series?.[metric] ?? [], times: null }
    })
    .filter((line) => line.points.length > 1)
  const all = lines.flatMap((line) => line.points)
  const low = all.length ? Math.min(...all) : 0
  const high = all.length ? Math.max(...all) : 0
  const current = data?.primary?.value
  const unit = data?.primary?.unit ?? ''
  //: A label for each line. The metric name is the fallback, not the choice:
  //: "wan_down" is a column name, "WAN in" is what the card already calls it.
  const labelFor = (metric: string): string => {
    if (data?.primary?.metric === metric) return tLabel(data.primary.label)
    const row = data?.secondary?.find((one) => one.metric === metric)
    return row ? tLabel(row.label) : metric
  }
  return (
    <div className="flex-1 flex flex-col min-h-0 px-3 pb-3">
      <div className="flex items-baseline gap-2">
        <span className="num text-2xl font-semibold">{formatValue(current, unit)}</span>
        <span className="text-[11px] text-muted truncate">{tLabel(data?.primary?.label)}</span>
        {!long && all.length > 1 && (
          <span className="ml-auto num text-[10px] text-faint whitespace-nowrap hidden @min-[360px]:inline">
            {t('card.min')} {formatValue(low)} · {t('card.max')} {formatValue(high)}
          </span>
        )}
        {ranges.length > 0 && (
          // ⚠️ Inside a card that is a link: a press here must not open the service.
          <span className={`${!long && all.length > 1 ? '' : 'ml-auto '}flex flex-none rounded-md bg-surface-hover p-0.5`} role="group" aria-label={t('card.range')}>
            {ranges.map((one) => (
              <button
                key={one}
                type="button"
                className={`rounded px-1.5 py-px text-[10.5px] ${range === one ? 'bg-bg text-ink shadow-sm' : 'text-muted hover:text-ink'}`}
                aria-pressed={range === one}
                onClick={(event) => {
                  event.stopPropagation()
                  setRange(one)
                }}
              >
                {one >= 8760 ? t('card.rangeYear') : one > 24 ? t('card.rangeDays', { count: Math.round(one / 24) }) : t('card.rangeHours', { count: one })}
              </button>
            ))}
          </span>
        )}
      </div>
      {long ? (
        <Suspense fallback={<div className="flex-1" />}>
          <LongChart
            widgetId={widget?.id ?? 0}
            metrics={Object.keys(data?.metrics ?? {})}
            days={Math.round((range ?? 168) / 24)}
            colours={SLICE_COLOURS}
            labelFor={labelFor}
            forecast={data?.forecast}
          />
        </Suspense>
      ) : (
      // ⚠️ The lines fill the box they are given, not a fixed 64 pixels: in a small card a fixed height ran
      // over the legend below and drew across its names (#65). The popup takes the place of the title.
      <div className="relative flex-1 min-h-[40px] mt-1" role="img" aria-label={t('card.history')}>
        {lines.length ? (
          <>
            <div className="absolute inset-0 overflow-hidden">
              {lines.map((line, index) => (
                <span key={line.metric} className="absolute inset-0">
                  <Sparkline
                    values={line.points}
                    height={64}
                    min={low}
                    max={high}
                    fill={lines.length === 1}
                    color={SLICE_COLOURS[index % SLICE_COLOURS.length]}
                    className="!h-full"
                  />
                </span>
              ))}
            </div>
            <ChartHover
              lines={lines.map((line, index) => ({ metric: line.metric, values: line.points, times: line.times, colour: SLICE_COLOURS[index % SLICE_COLOURS.length] }))}
              low={low}
              high={high}
              labelFor={labelFor}
            />
          </>
        ) : (
          <Empty>{t('card.collecting')}</Empty>
        )}
      </div>
      )}
      {/* The long chart draws its own lines; this legend names the short ones. */}
      {!long && lines.length > 1 && (
        <div className="flex flex-wrap gap-x-3 gap-y-0.5 mt-1">
          {lines.map((line, index) => (
            <span key={line.metric} className="flex items-center gap-1.5 text-[10px] text-muted">
              <span
                className="rounded-full"
                style={{ width: 7, height: 7, background: SLICE_COLOURS[index % SLICE_COLOURS.length] }}
              />
              {labelFor(line.metric)}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Timeline: a history the card brought with it
// ---------------------------------------------------------------------------

interface Line {
  key: string
  label: string
  /** [seconds since the epoch, value]; a null value is a gap. */
  points: [number, number | null][]
  /** A colour of its own, by name or #rrggbb (Prometheus' chart, #81); without one the line takes the card's next. */
  colour?: string
  /** The line's own unit, when the lines of a card measure different things. */
  unit?: string
}

/** A threshold drawn across the chart as a dashed line, in the colour it turns the card. */
interface Mark {
  value: number
  status: 'warn' | 'bad'
}

/**
 * A history over real time, drawn as a line or as bars.
 *
 * ⚠️ Not the same thing as ChartCard. That one draws what HexDeck collected,
 * which stops after 24 hours because that is how long the minute rows are
 * kept. This draws what the service handed over, which can be months, and the
 * points carry their own timestamps rather than being evenly spaced.
 */
export function TimelineCard({ data }: RenderProps) {
  const { t, i18n } = useTranslation()
  const meta = (data?.meta ?? {}) as { shape?: string; unit?: string; lines?: Line[]; marks?: Mark[]; failed?: { label: string; error: string }[] }
  const lines = (meta.lines ?? []).filter((line) => line.points?.length)
  const values = lines.flatMap((line) => line.points.map(([, v]) => v)).filter((v): v is number => v !== null)
  if (!lines.length || !values.length) {
    return <Empty>{tLabel(String(data?.meta?.empty ?? '')) || t('card.nothing')}</Empty>
  }
  const marks = (meta.marks ?? []).filter((mark) => typeof mark.value === 'number' && Number.isFinite(mark.value))
  const failed = meta.failed ?? []
  const colourOf = (line: Line, index: number) => curveColour(line.colour) ?? SLICE_COLOURS[index % SLICE_COLOURS.length]
  const times = lines.flatMap((line) => line.points.map(([at]) => at))
  const first = Math.min(...times)
  const last = Math.max(...times)
  const span = last - first || 1
  // ⚠️ From nought, not from the lowest reading. A line that starts at its own
  // minimum turns a 5% dip into a cliff, and this card exists to answer "is my
  // connection holding up", which is a question about the distance to zero.
  // Below nought only when a reading is: a rate of change can be negative.
  // A threshold is part of the picture, so the scale reaches it.
  const scaled = [...values, ...marks.map((mark) => mark.value)]
  const highest = Math.max(...scaled)
  const lowest = Math.min(0, ...scaled)
  const top = highest > 0 ? highest * 1.08 : 0
  const bottom = lowest < 0 ? lowest * 1.08 : 0
  const height = top - bottom || 1
  const W = 100
  const H = 46
  const at = (time: number) => ((time - first) / span) * W
  const up = (value: number) => H - ((value - bottom) / height) * H
  // A stretch of hours is told by the clock, one of days by the calendar.
  const short = span <= 12 * 3600
  const bars = meta.shape === 'bars'
  const width = bars ? Math.max(0.6, (W / Math.max(1, lines[0].points.length)) * (lines.length > 1 ? 0.38 : 0.8)) : 0
  const when = (seconds: number) =>
    short
      ? new Date(seconds * 1000).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' })
      : new Date(seconds * 1000).toLocaleDateString(i18n.language, { day: 'numeric', month: 'short' })

  return (
    <div className="flex-1 flex flex-col min-h-0 px-3 pb-2.5">
      <div className="flex items-baseline gap-2">
        <span className="num text-2xl font-semibold">{formatValue(data?.primary?.value, data?.primary?.unit ?? '', data?.primary?.decimals)}</span>
        {/* Named once. With several lines the legend below carries the names,
            and repeating the first one up here made the card say "Download"
            twice with nothing to tell the two apart. */}
        {lines.length === 1 && <span className="text-[11px] text-muted truncate">{tLabel(data?.primary?.label)}</span>}
        <span className="ml-auto num text-[10px] text-faint whitespace-nowrap">
          {t('card.min')} {formatValue(Math.min(...values))} · {t('card.max')} {formatValue(Math.max(...values))}
        </span>
      </div>
      <div className="relative flex-1 min-h-[40px] mt-1">
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="w-full h-full" role="img"
             aria-label={lines.map((line) => tLabel(line.label)).join(', ')}>
          {marks.map((mark) => (
            <line key={`${mark.status}-${mark.value}`} x1={0} x2={W} y1={up(mark.value)} y2={up(mark.value)} data-testid="timeline-mark"
                  stroke={mark.status === 'bad' ? 'var(--nd-bad)' : 'var(--nd-warn)'} strokeWidth="1" strokeDasharray="3 3"
                  vectorEffect="non-scaling-stroke" opacity={0.8} />
          ))}
          {lines.map((line, index) => {
            const colour = colourOf(line, index)
            if (bars) {
              return line.points.map(([time, value], point) =>
                value === null ? null : (
                  <rect
                    key={`${line.key}-${point}`}
                    x={Math.max(0, at(time) - width / 2 + (lines.length > 1 ? (index - 0.5) * width : 0))}
                    y={up(value)}
                    width={width}
                    height={Math.max(0.5, H - up(value))}
                    fill={colour}
                    opacity={0.85}
                  />
                ),
              )
            }
            // ⚠️ Broken into runs at every gap. One polyline through a missing
            // point would draw a straight line across the outage, which is the
            // one thing the reader must not be told.
            const runs: string[] = []
            let run: string[] = []
            for (const [time, value] of line.points) {
              if (value === null) {
                if (run.length > 1) runs.push(run.join(' '))
                run = []
                continue
              }
              run.push(`${at(time).toFixed(2)},${up(value).toFixed(2)}`)
            }
            if (run.length > 1) runs.push(run.join(' '))
            return runs.map((points, piece) => (
              <polyline key={`${line.key}-${piece}`} points={points} fill="none" stroke={colour}
                        strokeWidth="1.6" vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
            ))
          })}
        </svg>
        <TimelineHover
          lines={lines.map((line, index) => ({ key: line.key, label: tLabel(line.label), colour: colourOf(line, index), unit: line.unit ?? meta.unit ?? '', points: line.points }))}
          first={first}
          last={last}
          down={(value) => (up(value) / H) * 100}
          short={short}
        />
      </div>
      <div className="flex items-center gap-x-3 gap-y-0.5 flex-wrap mt-0.5">
        {lines.map((line, index) => (
          <span key={line.key} className="flex items-center gap-1.5 text-[10px] text-muted">
            <span className="rounded-full" style={{ width: 7, height: 7, background: colourOf(line, index) }} />
            {tLabel(line.label)}
          </span>
        ))}
        {/* A query that failed keeps its place in the legend, struck through, with Prometheus' reason on hover. */}
        {failed.map((one) => (
          <span key={one.label} className="flex items-center gap-1 text-[10px] text-warn" title={one.error} data-testid="timeline-failed">
            <span aria-hidden="true">!</span>
            <span className="line-through">{one.label}</span>
            <span className="sr-only">{one.error}</span>
          </span>
        ))}
        <span className="ml-auto num text-[10px] text-faint whitespace-nowrap">{when(first)} – {when(last)}</span>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Bars: the same rows a list draws, measured against the largest of them
// ---------------------------------------------------------------------------

/**
 * ⚠️ The scale is the biggest row, not the sum. These rows are a ranking
 * ("this indexer grabbed 40, that one 3"), not the parts of a whole, and
 * dividing by the sum would make every bar shrink as soon as a row is added.
 * The server has already refused this drawing for a card whose rows carry no
 * numbers, so a row without one here is a gap in a list that otherwise has
 * them: it keeps its place and shows no bar.
 */
export function BarsCard({ data, onAction, canAct, series }: RenderProps) {
  const { t } = useTranslation()
  const items = data?.items ?? []
  if (!items.length && !data?.error) return <Empty>{t('card.nothing')}</Empty>
  const numbers = items
    .map((item) => (typeof item.value === 'number' ? item.value : null))
    .filter((value): value is number => value !== null)
  const top = numbers.length ? Math.max(...numbers) : 0
  return (
    <div className="flex-1 min-h-0 flex flex-col">
      <ul className="flex-1 min-h-0 scroll px-3 pb-1 pt-0.5 flex flex-col gap-1.5">
        {items.map((item, index) => {
          const value = typeof item.value === 'number' ? item.value : null
          const status = statusOf(item.status)
          return (
            <li key={String(item.id ?? index)} className="grid grid-cols-[1fr_auto] gap-x-2 gap-y-0.5">
              <span className="text-[12px] truncate" title={String(item.title ?? '')}>
                {String(item.title ?? '')}
              </span>
              <span className="num text-[11px] text-muted whitespace-nowrap tabular-nums">
                {value === null ? '' : formatValue(value, String(item.unit ?? ''))}
              </span>
              <span className="col-span-2 bar" data-status={status}>
                <i style={{ width: value !== null && top > 0 ? `${Math.max(1.5, (value / top) * 100)}%` : 0 }} />
              </span>
            </li>
          )
        })}
      </ul>
      {data?.secondary?.length || data?.actions?.length ? (
        <div className="px-3 pb-2.5 pt-1 flex items-center justify-between gap-2 border-t border-line">
          <Chips items={data?.secondary} series={series} />
          <ActionButtons actions={data?.actions} onAction={onAction} canAct={canAct} compact />
        </div>
      ) : null}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Ring: the slices the fetch worked out, as parts of one whole
// ---------------------------------------------------------------------------

/** Six colours, in the order the slices arrive. Beyond that the ring is a
 *  guessing game, and the server keeps the slice count small. */
const SLICE_COLOURS = [
  'var(--nd-accent)',
  'var(--nd-unknown)',
  'var(--nd-warn)',
  'var(--nd-ok)',
  'var(--nd-bad)',
  'color-mix(in srgb, var(--nd-accent) 45%, transparent)',
]

export function RingCard({ data }: RenderProps) {
  const { t } = useTranslation()
  const slices = (Array.isArray(data?.meta?.ring) ? data.meta.ring : []) as { label: string; value: number }[]
  const whole = slices.reduce((sum, one) => sum + one.value, 0)
  if (!slices.length || whole <= 0) return <Empty>{t('card.nothing')}</Empty>
  // The circumference the dashes are cut from. r=42 in a 100-wide box leaves
  // room for the stroke, which is centred on the path and would otherwise be
  // clipped at the edges.
  const round = 2 * Math.PI * 42
  // Where each slice starts, worked out before anything is drawn: a running
  // total kept inside the map would be a write during render.
  const starts = slices.reduce<number[]>(
    (sofar, one) => [...sofar, sofar[sofar.length - 1] + (one.value / whole) * round],
    [0],
  )
  return (
    <div className="flex-1 min-h-0 flex items-center gap-3 px-3 pb-3 pt-1">
      <div className="shrink-0 flex flex-col items-center gap-1 max-w-[7rem]">
      <div className="relative" style={{ width: 92, height: 92 }}>
        <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90" aria-hidden="true">
          {slices.map((one, index) => {
            const length = (one.value / whole) * round
            const offset = -starts[index]
            return (
              <circle
                key={index}
                cx="50"
                cy="50"
                r="42"
                fill="none"
                stroke={SLICE_COLOURS[index % SLICE_COLOURS.length]}
                strokeWidth="14"
                strokeDasharray={`${length.toFixed(2)} ${(round - length).toFixed(2)}`}
                strokeDashoffset={offset.toFixed(2)}
              />
            )
          })}
        </svg>
        {/* The card's own headline, kept. Pi-hole's ring would otherwise lose
            the "18% blocked" it exists to say. Without one, the whole, which
            is the one number the legend does not carry: repeating the first
            slice there would print it twice on one card. */}
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="num text-lg font-semibold leading-none">
            {data?.primary?.value !== undefined && data?.primary?.value !== null
              ? formatValue(data.primary.value, data.primary.unit ?? '', data.primary.decimals)
              : formatValue(whole)}
          </span>
        </div>
      </div>
      {/* ⚠️ Under the ring, not inside it. The hole of a 92px ring with a
          14px stroke is 64px across, and "Heute geblockt" printed over the
          stroke and out the sides. */}
      <span className="text-[9px] text-faint truncate max-w-full text-center">
        {data?.primary?.label ? tLabel(data.primary.label) : t('card.total')}
      </span>
      </div>
      {/* The legend is not decoration: six colours nobody can name are six
          unlabelled slices, and the contrast work in 0.2.0 was for nothing if
          the only way to read a slice is its hue. */}
      <ul className="min-w-0 flex-1 flex flex-col gap-1 scroll">
        {slices.map((one, index) => (
          <li key={index} className="flex items-center gap-2 min-w-0">
            <span
              className="shrink-0 rounded-[3px]"
              style={{ width: 9, height: 9, background: SLICE_COLOURS[index % SLICE_COLOURS.length] }}
            />
            <span className="text-[11px] text-muted truncate flex-1">{tLabel(one.label)}</span>
            <span className="num text-[11px] whitespace-nowrap tabular-nums">{formatValue(one.value)}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

// ---------------------------------------------------------------------------
// App tile: launcher with reachability
// ---------------------------------------------------------------------------

export function AppTile({ widget, data, link }: RenderProps) {
  const { t } = useTranslation()
  const health = widget.health
  const window = String(widget.options?.bars ?? '24h')
  const status: Status = health ? (health.last_ok === null ? 'unknown' : health.last_ok ? 'ok' : 'bad') : 'unknown'
  // The tile's own line, else the one of the app it follows (issue #37).
  const description = String(data?.meta?.description || widget.app?.description || '')
  const href = safeUrl(link || widget.link || widget.service_link) || undefined
  const bars = health?.bars ?? []
  const Tag = href ? 'a' : 'div'
  return (
    <Tag
      href={href}
      target={href && data?.meta?.open_new_tab !== false ? '_blank' : undefined}
      rel="noopener noreferrer"
      className="flex-1 flex flex-col justify-center px-3 py-2 min-h-0 no-underline text-inherit"
    >
      <div className="flex items-center gap-3">
        <ServiceIcon icon={widget.icon} size={30} />
        <div className="min-w-0 flex-1">
          <div className="text-[13px] font-semibold truncate">{widget.title}</div>
          {description && <div className="text-[11px] text-muted truncate">{description}</div>}
        </div>
        <div className="flex flex-col items-end gap-1">
          <span className="dot" data-status={widget.options?.check === false ? 'unknown' : status} title={health?.cause ? t('dependencies.because', { name: health.cause }) : undefined} />
          {health?.last_latency_ms !== null && health?.last_latency_ms !== undefined && <span className="num text-[10px] text-faint">{health.last_latency_ms} ms</span>}
        </div>
      </div>
      <AvailabilityBars bars={bars} className="mt-2" title={t(`card.bars.${window}`, { defaultValue: t('card.bars.24h') })} />
    </Tag>
  )
}

// ---------------------------------------------------------------------------
// Projects: a roadmap of milestones, one project's state, the items to tick off.
// ---------------------------------------------------------------------------

type Grade = 'late' | 'soon' | 'open' | 'done'
interface RoadmapItem {
  id: number
  /** A milestone, or a dated item; a recurring item is maintenance. */
  kind?: 'milestone' | 'item'
  title: string
  project: string
  project_id?: number
  colour: string
  date: string | null
  days: number | null
  status: Grade
  repeat_days?: number
}

const GRADE_COLOUR: Record<Grade, string> = { late: 'var(--nd-bad)', soon: 'var(--nd-warn)', open: 'var(--nd-accent)', done: 'var(--nd-unknown)' }

function daysText(t: TFunction, days: number | null): string {
  if (days === null) return t('projects.noDate')
  if (days === 0) return t('projects.today')
  return days < 0 ? t('projects.daysLate', { count: -days }) : t('projects.daysLeft', { count: days })
}

/** "every 30 days" after a recurring item, or nothing. */
function repeatText(t: TFunction, days: number | undefined): string {
  return days ? ` · ↻ ${t('projects.card.every', { count: days })}` : ''
}

/**
 * A project card with no project yet. Whoever may edit the board picks one
 * of the existing projects or types the name of a new one; either way the
 * card's own settings are written, and the card comes back with the data.
 * Read directly rather than through the query cache: cards live on boards
 * and kiosk displays alike, and the list is a few rows.
 */
function NoProject({ widget, canEdit }: { widget: WidgetView; canEdit?: boolean }) {
  const { t } = useTranslation()
  const [existing, setExisting] = useState<ProjectView[] | null>(null)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    if (!canEdit) return
    let alive = true
    void listProjects()
      .then((rows) => alive && setExisting(rows))
      .catch(() => alive && setExisting([]))
    return () => {
      alive = false
    }
  }, [canEdit])
  const attach = (projectId: number) => {
    setBusy(true)
    void patch(`/widgets/${widget.id}`, { options: { ...(widget.options ?? {}), project: String(projectId) } }).finally(() => setBusy(false))
  }
  const create = () => {
    if (!name.trim()) return
    setBusy(true)
    void createProject({ name: name.trim() })
      .then((created) => attach(created.id))
      .catch(() => setBusy(false))
  }
  if (!canEdit) return <Empty>{t('projects.card.noProject')}</Empty>
  return (
    <div className="no-drag flex h-full flex-col justify-center gap-2 p-3 text-sm">
      {existing && existing.length > 0 && (
        <select className="input" aria-label={t('projects.card.pick')} value="" disabled={busy} onChange={(event) => event.target.value && attach(Number(event.target.value))}>
          <option value="">{t('projects.card.pick')}</option>
          {existing.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
      )}
      <div className="flex gap-2">
        <input
          className="input"
          aria-label={t('projects.card.newName')}
          placeholder={t('projects.card.newName')}
          value={name}
          disabled={busy}
          onChange={(event) => setName(event.target.value)}
          onKeyDown={(event) => event.key === 'Enter' && create()}
        />
        <button type="button" className="btn btn-accent flex-none" disabled={busy || !name.trim()} onClick={create}>
          {t('projects.card.create')}
        </button>
      </div>
    </div>
  )
}

/**
 * Every milestone on one line from today to the end of the horizon. Late
 * ones sit at the left edge, undated ones in a row under the line, so
 * "what is due in the next weeks" is the middle of the picture. Whoever may
 * act adds a milestone at the bottom and ticks one off by clicking it.
 */
export function RoadmapCard({ data, canAct }: RenderProps) {
  const { t } = useTranslation()
  const items = (data?.items ?? []) as unknown as RoadmapItem[]
  const meta = (data?.meta ?? {}) as { today?: string; weeks?: number; empty?: string; projects?: { id: number; name: string }[]; demo?: boolean }
  const span = Number(meta.weeks ?? 4) * 7
  const projects = meta.projects ?? []
  const editable = Boolean(canAct) && !meta.demo && projects.length > 0
  const [title, setTitle] = useState('')
  const [date, setDate] = useState('')
  const [projectId, setProjectId] = useState<number>(projects[0]?.id ?? 0)
  const add = () => {
    const target = projectId || projects[0]?.id
    if (!title.trim() || !target) return
    void addMilestone(target, { title: title.trim(), target_date: date || null })
      .then(() => {
        setTitle('')
        setDate('')
      })
      .catch(() => undefined)
  }
  const toggle = (m: RoadmapItem) => {
    if (!editable) return
    // A dated item is ticked like on the items card: a recurring one comes back with its next date.
    if (m.kind === 'item') void patchItem(m.id, { status: 'done' }).catch(() => undefined)
    else void patchMilestone(m.id, { status: m.status === 'done' ? 'open' : 'done' }).catch(() => undefined)
  }
  const tickLabel = (m: RoadmapItem) => (m.kind === 'item' ? (m.repeat_days ? t('projects.card.tick') : t('projects.card.finish')) : m.status === 'done' ? t('projects.card.reopen') : t('projects.card.finish'))
  const key = (m: RoadmapItem) => `${m.kind ?? 'milestone'}-${m.id}`
  const dated = items.filter((m) => m.date)
  const undated = items.filter((m) => !m.date)
  // Marks stay inside 3..97 % so a title at either end has room on both sides.
  const at = (m: RoadmapItem) => 3 + Math.max(0, Math.min(94, ((m.days ?? 0) / span) * 94))
  const align = (pct: number) => (pct < 15 ? 'left-0 translate-x-0' : pct > 85 ? 'right-0 translate-x-0' : 'left-1/2 -translate-x-1/2')
  // Two marks within a label's width of each other put the second label on a lower row, so neither hides the other.
  const rowOf = new Map<string, number>()
  const lastAt = [-100, -100]
  for (const m of dated) {
    const x = at(m)
    const row = x - lastAt[0] > 14 ? 0 : 1
    lastAt[row] = x
    rowOf.set(key(m), row)
  }
  const twoRows = [...rowOf.values()].some((row) => row === 1)
  const legend = (m: RoadmapItem, extra?: string) => {
    const inner = (
      <>
        <span className={`h-2 w-2 ${m.kind === 'item' ? 'rounded-full' : 'hex-clip'}`} style={{ background: GRADE_COLOUR[m.status] }} />
        <span className={m.status === 'done' ? 'line-through' : ''}>{m.title}</span> · {extra ?? daysText(t, m.days)}{repeatText(t, m.repeat_days)}
      </>
    )
    return editable ? (
      <button key={key(m)} type="button" data-grade={m.status} data-kind={m.kind ?? 'milestone'} className="no-drag flex items-center gap-1 text-left" onClick={() => toggle(m)} aria-label={`${tickLabel(m)}: ${m.title}`}>
        {inner}
      </button>
    ) : (
      <span key={key(m)} data-grade={m.status} data-kind={m.kind ?? 'milestone'} className="flex items-center gap-1">
        {inner}
      </span>
    )
  }
  return (
    <div className="flex h-full flex-col gap-2 p-3">
      {items.length === 0 ? (
        <Empty>{tLabel(String(meta.empty ?? '')) || t('card.nothing')}</Empty>
      ) : (
        <>
          <div className="flex items-baseline justify-between text-xs text-muted">
            <span>{tLabel(String(data?.primary?.label ?? ''))}</span>
            <span className="num text-lg font-semibold text-ink">{String(data?.primary?.value ?? 0)}</span>
          </div>
          <div className="relative mt-4 h-px w-full bg-line-strong">
            <span className="absolute -top-2 h-4 w-px bg-accent" style={{ left: '3%' }} aria-hidden="true" />
            {dated.map((m) => (
              <div key={key(m)} data-grade={m.status} className="absolute -top-1.5" style={{ left: `${at(m)}%` }} title={`${m.project} · ${m.date}`}>
                <span className={`block h-3 w-3 ${m.kind === 'item' ? 'rounded-full' : 'hex-clip'}`} style={{ background: m.colour || GRADE_COLOUR[m.status], outline: `2px solid ${GRADE_COLOUR[m.status]}`, outlineOffset: 1 }} />
                <span className={`roadmap-label absolute whitespace-nowrap text-[11px] ${rowOf.get(key(m)) ? 'top-8' : 'top-4'} ${align(at(m))}`}>{m.title}</span>
              </div>
            ))}
          </div>
          <div className={`${twoRows ? 'mt-10' : 'mt-6'} flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-muted`}>
            {dated.map((m) => legend(m))}
            {undated.map((m) => (
              <span key={key(m)} data-undated="" className="opacity-70">{legend(m, t('projects.noDate'))}</span>
            ))}
          </div>
        </>
      )}
      {editable && (
        <div className="no-drag mt-auto flex flex-wrap gap-1 text-xs">
          <input className="input h-8 min-w-0 flex-1 text-xs" aria-label={t('projects.card.newMilestone')} placeholder={t('projects.card.newMilestone')} value={title} onChange={(e) => setTitle(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && add()} />
          <input className="input h-8 w-36 text-xs" type="date" aria-label={t('projects.page.date')} value={date} onChange={(e) => setDate(e.target.value)} />
          {projects.length > 1 && (
            <select className="input h-8 w-32 text-xs" aria-label={t('projects.card.pick')} value={projectId} onChange={(e) => setProjectId(Number(e.target.value))}>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          )}
          <button type="button" className="btn h-8 flex-none" disabled={!title.trim()} onClick={add} aria-label={t('projects.card.addMilestone')}>+</button>
        </div>
      )}
    </div>
  )
}

/** One project: its colour and state, the next milestone, how much is done, the repositories it reads. */
export function ProjectCard({ widget, data, canEdit }: RenderProps) {
  const { t } = useTranslation()
  const meta = (data?.meta ?? {}) as { name?: string; colour?: string; status?: string; next?: RoadmapItem | null; empty?: string }
  if (!meta.name) return <NoProject widget={widget} canEdit={canEdit} />
  const percent = Number(data?.primary?.value ?? 0)
  const repos = (data?.items ?? []) as unknown as { repo: string; url: string }[]
  return (
    <div className="flex h-full flex-col gap-2 p-3">
      <div className="flex items-center gap-2">
        <span className="h-3 w-3 hex-clip" style={{ background: meta.colour || 'var(--nd-accent)' }} />
        <span className="font-semibold">{meta.name}</span>
        <span className="chip ml-auto">{t(`projects.status.${meta.status ?? 'active'}`)}</span>
      </div>
      {meta.next && (
        <div className="text-xs text-muted" data-grade={meta.next.status}>
          {t('projects.next')}: <span className="text-ink">{meta.next.title}</span> · {daysText(t, meta.next.days)}
        </div>
      )}
      <div className="flex items-center gap-2 text-xs">
        <div className="h-1.5 flex-1 overflow-hidden rounded bg-surface-hover" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
          <div className="h-full bg-accent" style={{ width: `${percent}%` }} />
        </div>
        <span className="num">{percent}%</span>
      </div>
      <div className="flex flex-wrap gap-1 text-[11px] text-muted">
        {(data?.secondary ?? []).map((s) => (
          <span key={String(s.label)} className="chip">
            {tLabel(String(s.label))} <b>{String(s.value)}</b>
          </span>
        ))}
      </div>
      {repos.length > 0 && (
        <div className="mt-auto flex flex-wrap gap-1">
          {repos.map((r) => (
            <a key={r.repo} className="chip no-drag" href={r.url} target="_blank" rel="noreferrer">
              {r.repo}
            </a>
          ))}
        </div>
      )}
    </div>
  )
}

type ItemStatus = 'todo' | 'doing' | 'done'
const NEXT_STATUS: Record<ItemStatus, ItemStatus> = { todo: 'doing', doing: 'done', done: 'todo' }
const ITEM_COLOUR: Record<ItemStatus, string> = { todo: 'var(--nd-unknown)', doing: 'var(--nd-accent)', done: 'var(--nd-ok)' }
interface ProjectItemRow {
  id: number
  title: string
  notes: string
  status: ItemStatus
  milestone: string
  issue: string
  url: string
  due_on?: string | null
  days?: number | null
  repeat_days?: number
  due?: Grade
}

/**
 * When an item is due and how often it comes back. Read-only it is a
 * coloured note; whoever may act clicks it (or the calendar on a row
 * without a date) and gets a date and an "every N days" to fill in.
 */
function ItemDue({ row, editable, open, setOpen }: { row: ProjectItemRow; editable: boolean; open: boolean; setOpen: (open: boolean) => void }) {
  const { t } = useTranslation()
  const [date, setDate] = useState(row.due_on ?? '')
  const [every, setEvery] = useState(String(row.repeat_days ?? 0))
  const grade: Grade = row.due ?? 'open'
  const note = row.due_on ? (
    <span className="whitespace-nowrap text-[11px]" data-due={grade} style={{ color: row.status === 'done' ? undefined : GRADE_COLOUR[grade] }}>
      {daysText(t, row.days ?? null)}{repeatText(t, row.repeat_days)}
    </span>
  ) : null
  if (!editable) return note
  if (!open) {
    return note ? (
      <button type="button" className="no-drag flex-none" title={t('projects.card.due')} aria-label={`${t('projects.card.due')}: ${row.title}`} onClick={() => setOpen(true)}>
        {note}
      </button>
    ) : (
      <button type="button" className="no-drag flex-none text-faint opacity-0 group-hover:opacity-100 focus:opacity-100" aria-label={`${t('projects.card.setDue')}: ${row.title}`} onClick={() => setOpen(true)}>
        <CalendarClock size={12} />
      </button>
    )
  }
  const save = () => {
    setOpen(false)
    const repeat = Math.max(0, Number(every) || 0)
    const body: Parameters<typeof patchItem>[1] = {}
    if (date && date !== row.due_on) body.due_on = date
    if (!date && row.due_on) body.clear_due = true
    if (repeat !== (row.repeat_days ?? 0)) body.repeat_days = repeat
    if (Object.keys(body).length) void patchItem(row.id, body).catch(() => undefined)
  }
  return (
    <span className="no-drag flex basis-full items-center gap-1 pl-5">
      <input className="input h-7 w-32 text-xs" type="date" aria-label={t('projects.card.due')} value={date} onChange={(e) => setDate(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && save()} />
      <input className="input h-7 w-14 text-xs" type="number" min={0} aria-label={t('projects.card.repeat')} title={t('projects.card.repeat')} value={every} onChange={(e) => setEvery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && save()} />
      <button type="button" className="btn h-7 text-xs" onClick={save}>{t('common.save')}</button>
    </span>
  )
}

/** The title of an item: a click on it opens it for a rename, Enter or leaving saves, Escape gives up. */
function ItemTitle({ row, editable }: { row: ProjectItemRow; editable: boolean }) {
  const { t } = useTranslation()
  const [draft, setDraft] = useState<string | null>(null)
  const done = row.status === 'done' ? 'line-through' : ''
  if (!editable) return <span className={`truncate ${done}`}>{row.title}</span>
  if (draft === null) {
    return (
      <button type="button" className={`no-drag min-w-0 truncate text-left ${done}`} title={t('projects.card.rename')} onClick={() => setDraft(row.title)}>
        {row.title}
      </button>
    )
  }
  const commit = () => {
    const title = draft.trim()
    setDraft(null)
    if (title && title !== row.title) void patchItem(row.id, { title }).catch(() => undefined)
  }
  return (
    <input
      className="input h-7 min-w-0 flex-1 text-sm"
      aria-label={t('projects.card.rename')}
      autoFocus
      value={draft}
      onChange={(e) => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === 'Enter') commit()
        if (e.key === 'Escape') setDraft(null)
      }}
    />
  )
}

/**
 * The items of a project. The mark cycles the state, a click on the title
 * renames, a drag reorders, the last row adds; all through the projects
 * API, and the card fetches itself again once the server has rescheduled
 * it. Without the right to act the rows are drawn and nothing on them is a
 * control.
 */
export function ItemsCard({ widget, data, canAct, canEdit }: RenderProps) {
  const { t } = useTranslation()
  const rows = (data?.items ?? []) as unknown as ProjectItemRow[]
  const meta = (data?.meta ?? {}) as { project_id?: number; name?: string; empty?: string; demo?: boolean }
  const [dragging, setDragging] = useState<number | null>(null)
  const [order, setOrder] = useState<number[] | null>(null)
  const [title, setTitle] = useState('')
  const [editing, setEditing] = useState<number | null>(null)
  const editable = Boolean(canAct) && !meta.demo
  if (!meta.name && !meta.demo) return <NoProject widget={widget} canEdit={canEdit} />
  const shown = order ? order.map((id) => rows.find((r) => r.id === id)).filter((r): r is ProjectItemRow => Boolean(r)) : rows
  const cycle = (row: ProjectItemRow) => {
    void patchItem(row.id, { status: NEXT_STATUS[row.status] }).catch(() => undefined)
  }
  const remove = (row: ProjectItemRow) => {
    void deleteItem(row.id).catch(() => undefined)
  }
  const add = () => {
    if (!title.trim() || !meta.project_id) return
    void addItem(meta.project_id, { title: title.trim() })
      .then(() => setTitle(''))
      .catch(() => undefined)
  }
  const dropOn = (target: number) => {
    if (dragging === null || dragging === target) return
    const ids = shown.map((r) => r.id)
    ids.splice(ids.indexOf(dragging), 1)
    ids.splice(ids.indexOf(target), 0, dragging)
    setOrder(ids)
    setDragging(null)
    if (meta.project_id) void orderItems(meta.project_id, ids).catch(() => setOrder(null))
  }
  const mark = (row: ProjectItemRow) => <span className="h-3 w-3 flex-none hex-clip" data-status={row.status} style={{ background: ITEM_COLOUR[row.status] }} />
  return (
    <div className="flex h-full flex-col">
      <ul className="flex flex-1 flex-col gap-1 overflow-auto p-2">
        {shown.length === 0 && <li className="p-2 text-sm text-muted">{tLabel(String(meta.empty ?? '')) || t('card.nothing')}</li>}
        {shown.map((row) => (
          <li
            key={row.id}
            className={`group flex items-center gap-2 rounded px-1 py-0.5 text-sm ${editing === row.id ? 'flex-wrap' : ''} ${row.status === 'done' ? 'opacity-60' : ''}`}
            draggable={editable}
            onDragStart={() => setDragging(row.id)}
            onDragOver={(event) => editable && event.preventDefault()}
            onDrop={() => dropOn(row.id)}
          >
            {editable ? (
              <button type="button" className="no-drag flex-none" aria-label={`${t(`projects.item.${row.status}`)}: ${row.title}`} onClick={() => cycle(row)}>
                {mark(row)}
              </button>
            ) : (
              mark(row)
            )}
            <ItemTitle row={row} editable={editable} />
            <span className="ml-auto" />
            <ItemDue row={row} editable={editable} open={editing === row.id} setOpen={(open) => setEditing(open ? row.id : null)} />
            {row.milestone && <span className="truncate text-[11px] text-faint">{row.milestone}</span>}
            {row.url && (
              <a className="no-drag flex-none text-[11px] text-accent" href={row.url} target="_blank" rel="noreferrer">
                #{row.issue.split('#')[1]}
              </a>
            )}
            {editable && (
              <button type="button" className="no-drag flex-none text-faint opacity-0 hover:text-bad group-hover:opacity-100 focus:opacity-100" aria-label={`${t('common.delete')}: ${row.title}`} onClick={() => remove(row)}>
                ×
              </button>
            )}
          </li>
        ))}
      </ul>
      {editable && (
        <div className="no-drag flex gap-1 border-t border-line p-2">
          <input className="input h-8 min-w-0 flex-1 text-xs" aria-label={t('projects.card.newItem')} placeholder={t('projects.card.newItem')} value={title} onChange={(e) => setTitle(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && add()} />
          <button type="button" className="btn h-8 flex-none" disabled={!title.trim()} onClick={add} aria-label={t('projects.card.addItem')}>+</button>
        </div>
      )}
    </div>
  )
}

/**
 * A list to tick off. The items live in the card's own options and are
 * written back through an address of the card's own, like the notepad: a
 * viewer may tick where the card says so, and reaches nothing else.
 */
export function TodoCard({ widget, data, canEdit }: RenderProps) {
  const { t } = useTranslation()
  const meta = (data?.meta ?? {}) as { empty?: string; open?: boolean; hide_done?: boolean; demo?: boolean }
  const served = (data?.items ?? []) as { title?: unknown; done?: unknown }[]
  const [items, setItems] = useState<{ title: string; done: boolean }[]>([])
  // ⚠️ The local list stands until the server says the same thing back.
  // Dropping it as soon as the save answered put the card back to the list of
  // the last fetch: a line just typed in flickered away and returned half a
  // minute later, when the card next refreshed.
  const [dirty, setDirty] = useState(false)
  const [adding, setAdding] = useState('')
  const fromServer = served.map((row) => ({ title: String(row.title ?? ''), done: Boolean(row.done) }))
  const rows = dirty ? items : fromServer
  /** The list as one string, so two of them can be compared in a dependency list. */
  const written = (list: { title: string; done: boolean }[]) => list.map((one) => (one.done ? 'x ' : '') + one.title).join('\n')
  const stamp = written(fromServer)
  const mine = written(items)
  useEffect(() => {
    setDirty((waiting) => (waiting && stamp === mine ? false : waiting))
  }, [stamp, mine])
  const mayWrite = (meta.open ?? Boolean(widget.options?.open)) || Boolean(canEdit)
  const save = (next: { title: string; done: boolean }[]) => {
    setItems(next)
    setDirty(true)
    void post(`/widgets/${widget.id}/todo`, { items: next }).catch(() => undefined)
  }
  if (!rows.length && !mayWrite) return <Empty>{meta.empty ? tLabel(meta.empty) : t('card.nothing')}</Empty>
  return (
    <div className="flex-1 min-h-0 flex flex-col">
      <ul className="flex-1 min-h-0 scroll px-1.5 pb-1">
        {rows.map((row, index) => (
          <li key={index} className="group/row flex items-center gap-2 px-1.5 py-1 rounded-lg hover:bg-surface-hover">
            <input
              type="checkbox"
              className="no-drag accent-accent"
              checked={row.done}
              disabled={!mayWrite || meta.demo}
              aria-label={row.title}
              onChange={(event) => save(rows.map((one, at) => (at === index ? { ...one, done: event.target.checked } : one)))}
            />
            <span className={`flex-1 truncate text-[13px] ${row.done ? 'text-muted line-through' : ''}`}>{row.title}</span>
            {mayWrite && !meta.demo && (
              <button
                type="button"
                className="no-drag flex-none text-faint opacity-0 hover:text-bad group-hover/row:opacity-100 focus:opacity-100"
                aria-label={`${t('common.delete')}: ${row.title}`}
                onClick={() => save(rows.filter((_one, at) => at !== index))}
              >
                ×
              </button>
            )}
          </li>
        ))}
        {!rows.length && <li className="p-2 text-sm text-muted">{meta.empty ? tLabel(meta.empty) : t('card.nothing')}</li>}
      </ul>
      {mayWrite && !meta.demo && (
        <div className="no-drag flex gap-1 border-t border-line p-2">
          <input
            className="input h-8 min-w-0 flex-1 text-xs"
            aria-label={t('todo.add')}
            placeholder={t('todo.add')}
            value={adding}
            onChange={(event) => setAdding(event.target.value)}
            onKeyDown={(event) => {
              if (event.key !== 'Enter' || !adding.trim()) return
              save([...rows, { title: adding.trim(), done: false }])
              setAdding('')
            }}
          />
          <button
            type="button"
            className="btn h-8 flex-none"
            disabled={!adding.trim()}
            aria-label={t('todo.add')}
            onClick={() => {
              save([...rows, { title: adding.trim(), done: false }])
              setAdding('')
            }}
          >
            +
          </button>
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Notepad: a card typed into on the board, kept in the card's own options.
// ---------------------------------------------------------------------------

/**
 * The text lives in the widget's options, so a save is an ordinary change
 * of the card's settings and needs the right to edit the board. While the
 * card has the focus the local text wins; what the server sends back lands
 * only once the writer has left, so a save never overwrites a keystroke.
 */
export function NotepadCard({ widget, data, canEdit }: RenderProps) {
  const { t } = useTranslation()
  const meta = (data?.meta ?? {}) as { content?: string; mono?: boolean; open?: boolean; demo?: boolean }
  const served = String(meta.content ?? widget.options?.content ?? '')
  const [text, setText] = useState(served)
  const [dirty, setDirty] = useState(false)
  const [failed, setFailed] = useState(false)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => {
    if (!dirty) setText(served)
  }, [served, dirty])
  const save = (content: string) => {
    window.clearTimeout(timer.current)
    // Its own address: it writes the text and nothing else, so a viewer may use it where the card says so.
    void post(`/widgets/${widget.id}/notepad`, { content })
      .then(() => {
        setDirty(false)
        setFailed(false)
      })
      .catch(() => setFailed(true))
  }
  const change = (content: string) => {
    setText(content)
    setDirty(true)
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => save(content), 800)
  }
  const font = meta.mono ? 'font-mono' : ''
  // Open to everyone who may see the board, or the usual right to edit.
  const mayWrite = (meta.open ?? Boolean(widget.options?.open)) || Boolean(canEdit)
  if (!mayWrite || meta.demo) {
    return <pre className={`h-full overflow-auto whitespace-pre-wrap p-3 text-sm ${meta.mono ? '' : 'font-sans'}`}>{text || t('notepad.empty')}</pre>
  }
  return (
    <div className="relative h-full">
      <textarea
        className={`no-drag h-full w-full resize-none bg-transparent p-3 text-sm outline-none rounded-[inherit] focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent/50 ${font}`}
        aria-label={widget.title || t('notepad.title')}
        placeholder={t('notepad.placeholder')}
        value={text}
        onChange={(event) => change(event.target.value)}
        onBlur={() => dirty && save(text)}
      />
      {failed && <span className="absolute bottom-1 right-2 text-[11px] text-bad">{t('notepad.failed')}</span>}
    </div>
  )
}
