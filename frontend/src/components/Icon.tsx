'use client';

/**
 * Central icon registry.
 *
 * The single source of truth mapping SEMANTIC keys -> Lucide icon components.
 * Usage:
 *   <Icon name="dashboard" className="h-5 w-5" />
 * Config arrays keep serializable string keys (icon: 'dashboard') and render
 * through <Icon>. To restyle or swap the icon set, change this one file.
 *
 * Lucide icons draw with `currentColor`, so they inherit text color (and the
 * app's dark-mode layer) automatically — set color/size via className.
 */
import {
  // Navigation
  LayoutDashboard, LineChart, Wallet, Receipt, ChartColumn, CreditCard,
  RefreshCw, Building2, FileText, Target, FileBarChart, BrainCircuit,
  Lightbulb, ShieldCheck, Bell, UserCircle, BookOpen, Upload, Download, LogOut,
  // Actions
  Plus, Pencil, Trash2, X, Eye, EyeOff, Search, SlidersHorizontal, ArrowRight,
  ChevronRight, ChevronDown, Menu, Check, Pin, Calendar, PenLine, ClipboardList,
  // Status
  CheckCircle2, AlertTriangle, CircleAlert, Info,
  // Finance concepts
  TrendingUp, TrendingDown, Briefcase, Banknote, PiggyBank, Landmark, Coins,
  ArrowUpCircle, ArrowDownCircle, Sparkles, FileSpreadsheet, Bot,
  // Theme / language / auth
  Sun, Moon, Languages, Globe, Mail, Lock, User, LogIn, Home,
  // Marketing / misc concepts
  Settings, Rocket, Zap, Smartphone, Palette, Clock, Laptop, Megaphone,
  Star, Heart, Gift, Users, Wrench, Flag, ThumbsUp, ArrowLeft, CircleDollarSign,
  Infinity as InfinityIcon, MessageCircle, Monitor,
  type LucideIcon, type LucideProps,
} from 'lucide-react';

export const ICONS = {
  // ---- Navigation ----
  dashboard: LayoutDashboard,
  analytics: LineChart,
  income: Wallet,
  expenses: Receipt,
  budget: ChartColumn,
  debts: CreditCard,
  subscriptions: RefreshCw,
  assets: Building2,
  invoices: FileText,
  goals: Target,
  reports: FileBarChart,
  'ai-behavior': BrainCircuit,
  'ai-recommendations': Lightbulb,
  'admin-reports': ShieldCheck,
  notifications: Bell,
  profile: UserCircle,
  guide: BookOpen,
  export: Upload,
  import: Download,
  logout: LogOut,
  home: Home,

  // ---- Actions ----
  add: Plus,
  edit: Pencil,
  delete: Trash2,
  close: X,
  view: Eye,
  hide: EyeOff,
  search: Search,
  filter: SlidersHorizontal,
  refresh: RefreshCw,
  upload: Upload,
  download: Download,
  'arrow-right': ArrowRight,
  chevron: ChevronRight,
  'chevron-down': ChevronDown,
  menu: Menu,
  check: Check,
  pin: Pin,
  note: PenLine,
  list: ClipboardList,
  calendar: Calendar,

  // ---- Status ----
  success: CheckCircle2,
  warning: AlertTriangle,
  danger: CircleAlert,
  info: Info,

  // ---- Finance concepts ----
  money: Wallet,
  cash: Banknote,
  other: Banknote,
  salary: Wallet,
  freelance: Briefcase,
  investment: TrendingUp,
  business: Building2,
  'add-income': ArrowUpCircle,
  'add-expense': ArrowDownCircle,
  'trend-up': TrendingUp,
  'trend-down': TrendingDown,
  chart: LineChart,
  savings: PiggyBank,
  bank: Landmark,
  coins: Coins,
  spreadsheet: FileSpreadsheet,
  ai: Bot,
  idea: Lightbulb,
  sparkles: Sparkles,
  document: FileText,

  // ---- Theme / language / auth ----
  sun: Sun,
  moon: Moon,
  language: Languages,
  globe: Globe,
  email: Mail,
  password: Lock,
  user: User,
  login: LogIn,

  // ---- Marketing / misc concepts ----
  settings: Settings,
  security: Lock,
  rocket: Rocket,
  zap: Zap,
  mobile: Smartphone,
  design: Palette,
  clock: Clock,
  laptop: Laptop,
  megaphone: Megaphone,
  star: Star,
  heart: Heart,
  gift: Gift,
  users: Users,
  maintenance: Wrench,
  flag: Flag,
  'thumbs-up': ThumbsUp,
  back: ArrowLeft,
  dollar: CircleDollarSign,
  infinity: InfinityIcon,
  chat: MessageCircle,
  monitor: Monitor,
} as const;

export type IconName = keyof typeof ICONS;

export interface IconProps extends LucideProps {
  /** Semantic key from ICONS, e.g. "dashboard". */
  name: IconName | string;
}

/**
 * Render a registry icon by semantic name. Unknown names fall back to an info
 * glyph (and warn in dev) so a typo never crashes the UI.
 */
export function Icon({ name, className, ...props }: IconProps) {
  const Cmp: LucideIcon = (ICONS as Record<string, LucideIcon>)[name] ?? Info;
  if (process.env.NODE_ENV !== 'production' && !(name in ICONS)) {
    // eslint-disable-next-line no-console
    console.warn(`[Icon] unknown icon name: "${name}"`);
  }
  return <Cmp className={className} aria-hidden {...props} />;
}

export default Icon;
