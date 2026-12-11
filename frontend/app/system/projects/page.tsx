'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { usePreferences } from '@/contexts/PreferencesContext';
import { loadAllPages, projectsAPI } from '@/lib/api';
import { CURRENCIES } from '@/lib/currencies';
import { formatAmount } from '@/lib/format';

type Project = { id: number; title: string; currency: string; start_date: string; end_date: string };
type CashFlow = { id: number; name: string; date: string; amount: string; currency: string };
type Metrics = {
  currency: string;
  npv: number;
  irr: number | null;
  annual_irr: number | null;
  roi: number | null;
  profitability_index: number | null;
  payback_period: number | null;
  break_even_point: number | null;
  cash_flows: number[];
};

const inputClass = 'rounded-lg border border-slate-300 px-3 py-2 bg-white';
const buttonClass = 'rounded-lg bg-indigo-700 px-4 py-2 font-medium text-white disabled:opacity-50';

export default function ProjectsPage() {
  const { language } = useLanguage();
  const { preferences } = usePreferences();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [kind, setKind] = useState<'revenue' | 'expense'>('revenue');
  const [items, setItems] = useState<{ revenue: CashFlow[]; expense: CashFlow[] }>({ revenue: [], expense: [] });
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const tr = (ar: string, en: string) => language === 'ar' ? ar : en;
  const project = projects.find((item) => item.id === selected);
  const unavailable = tr('غير متاح', 'Unavailable');

  useEffect(() => {
    let current = true;
    loadAllPages<Project>((page) => projectsAPI.list({ page })).then((rows) => {
      if (current) {
        setProjects(rows);
        setSelected(rows[0]?.id ?? null);
        setShowNew(!rows.length);
      }
    }).catch((reason: Error) => { if (current) setError(reason.message); });
    return () => { current = false; };
  }, []);

  function loadDetails(id: number) {
    return Promise.all([
      projectsAPI.cashFlows(id, 'revenue'),
      projectsAPI.cashFlows(id, 'expense'),
      projectsAPI.feasibility(id).then(({ data }) => ({ data, error: '' }))
        .catch((reason: Error) => ({ data: null, error: reason.message })),
    ]);
  }

  useEffect(() => {
    if (selected === null) return;
    let current = true;
    setMetrics(null);
    setItems({ revenue: [], expense: [] });
    setError('');
    loadDetails(selected).then(([revenue, expense, result]) => {
      if (!current) return;
      setItems({ revenue: revenue.data, expense: expense.data });
      setMetrics(result.data);
      setError(result.error);
    }).catch((reason: Error) => { if (current) setError(reason.message); });
    return () => { current = false; };
  }, [selected]);

  async function createProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError('');
    try {
      const { data } = await projectsAPI.create({
        ...values, budget: '0', cost_estimate: '0', initial_investment: values.initial_investment || null,
      });
      setProjects((rows) => [data, ...rows]);
      setSelected(data.id);
      setShowNew(false);
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function addCashFlow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!project) return;
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    setBusy(true);
    setError('');
    try {
      await projectsAPI.addCashFlow(project.id, kind, {
        ...values, frequency: values.frequency || 'one_time', is_recurring: Boolean(values.frequency),
      });
      form.reset();
      const [revenue, expense, result] = await loadDetails(project.id);
      setItems({ revenue: revenue.data, expense: expense.data });
      setMetrics(result.data);
      setError(result.error);
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const percent = (value: number | null) => value === null ? unavailable : `${value.toFixed(2)}%`;
  const amount = (value: number | null, currency: string) => value === null ? unavailable : formatAmount(value, currency);
  return (
    <section className="mx-auto max-w-6xl space-y-6 p-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-3xl font-bold text-slate-900">{tr('جدوى المشاريع', 'Project feasibility')}</h1>
        <button type="button" className={buttonClass} onClick={() => setShowNew((visible) => !visible)}>
          {tr('مشروع جديد', 'New project')}
        </button>
      </header>
      {error && <p role="alert" className="rounded-lg bg-amber-50 p-3 text-amber-900">{error}</p>}
      {showNew && (
        <form onSubmit={createProject} className="grid gap-4 rounded-xl bg-slate-50 p-4 sm:grid-cols-2">
          <label className="grid gap-1">{tr('اسم المشروع', 'Project title')}<input required name="title" className={inputClass} /></label>
          <label className="grid gap-1">{tr('العميل', 'Client')}<input required name="client_name" className={inputClass} /></label>
          <label className="grid gap-1">{tr('تاريخ البداية', 'Start date')}<input required name="start_date" type="date" className={inputClass} /></label>
          <label className="grid gap-1">{tr('تاريخ النهاية', 'End date')}<input required name="end_date" type="date" className={inputClass} /></label>
          <label className="grid gap-1">{tr('الاستثمار الأولي', 'Initial investment')}<input name="initial_investment" type="number" min="0" step="0.01" className={inputClass} /></label>
          <label className="grid gap-1">{tr('معدل الخصم السنوي (%)', 'Annual discount rate (%)')}<input name="discount_rate" required type="number" min="-99.99" step="0.01" defaultValue="5" className={inputClass} /></label>
          <label className="grid gap-1">{tr('العملة', 'Currency')}<select name="currency" defaultValue={preferences.currency} className={inputClass}>{CURRENCIES.map(({ code }) => <option key={code}>{code}</option>)}</select></label>
          <button disabled={busy} className={`${buttonClass} self-end`}>{tr('حفظ المشروع', 'Save project')}</button>
        </form>
      )}
      {projects.length > 0 && (
        <label className="grid max-w-xl gap-1">{tr('المشروع', 'Project')}
          <select value={selected ?? ''} onChange={(event) => setSelected(Number(event.target.value))} className={inputClass}>
            {projects.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
          </select>
        </label>
      )}
      {metrics && (
        <dl className="grid gap-3 sm:grid-cols-3">
          {[
            [tr('صافي القيمة الحالية', 'Net present value'), amount(metrics.npv, metrics.currency)],
            [tr('العائد الداخلي الشهري', 'Monthly IRR'), percent(metrics.irr)],
            [tr('العائد الداخلي السنوي المركب', 'Annualized IRR'), percent(metrics.annual_irr)],
            [tr('العائد على الاستثمار', 'Return on investment'), percent(metrics.roi)],
            [tr('مؤشر الربحية', 'Profitability index'), metrics.profitability_index?.toFixed(2) ?? unavailable],
            [tr('فترة الاسترداد بالأشهر', 'Payback in months'), metrics.payback_period?.toFixed(2) ?? unavailable],
            [tr('إيراد نقطة التعادل', 'Break-even revenue'), amount(metrics.break_even_point, metrics.currency)],
          ].map(([label, value]) => (
            <div key={label} className="rounded-xl border border-slate-200 bg-white p-4">
              <dt className="text-sm text-slate-600">{label}</dt><dd className="mt-1 text-xl font-semibold">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {project && (
        <div className="grid gap-4 lg:grid-cols-2">
          <form key={project.id} onSubmit={addCashFlow} className="grid gap-3 rounded-xl bg-slate-50 p-4">
            <h2 className="text-lg font-semibold">{tr('إضافة تدفق نقدي', 'Add cash flow')}</h2>
            <label className="grid gap-1">{tr('النوع', 'Type')}<select value={kind} onChange={(event) => setKind(event.target.value as typeof kind)} className={inputClass}>
              <option value="revenue">{tr('إيراد', 'Revenue')}</option><option value="expense">{tr('مصروف', 'Expense')}</option>
            </select></label>
            <label className="grid gap-1">{tr('الوصف', 'Description')}<input name="name" required className={inputClass} /></label>
            <label className="grid gap-1">{tr('المبلغ', 'Amount')}<input name="amount" required type="number" min="0" step="0.01" className={inputClass} /></label>
            <label className="grid gap-1">{tr('التاريخ', 'Date')}<input name="date" required type="date" min={project.start_date} max={project.end_date} className={inputClass} /></label>
            <label className="grid gap-1">{tr('العملة', 'Currency')}<select name="currency" defaultValue={project.currency} className={inputClass}>{CURRENCIES.map(({ code }) => <option key={code}>{code}</option>)}</select></label>
            <label className="grid gap-1">{tr('الدورية', 'Frequency')}<select name="frequency" className={inputClass}>
              <option value="">{tr('مرة واحدة', 'One time')}</option><option value="monthly">{tr('شهري', 'Monthly')}</option>
              <option value="quarterly">{tr('ربع سنوي', 'Quarterly')}</option><option value="yearly">{tr('سنوي', 'Yearly')}</option>
            </select></label>
            {kind === 'expense' && <label className="grid gap-1">{tr('سلوك التكلفة', 'Cost behavior')}<select name="cost_behavior" className={inputClass}>
              <option value="">{tr('غير مصنفة', 'Unclassified')}</option><option value="fixed">{tr('ثابتة', 'Fixed')}</option><option value="variable">{tr('متغيرة', 'Variable')}</option>
            </select></label>}
            <button disabled={busy} className={buttonClass}>{tr('حفظ التدفق', 'Save cash flow')}</button>
          </form>
          <section className="space-y-4 rounded-xl border border-slate-200 p-4">
            <h2 className="text-lg font-semibold">{tr('التدفقات المسجّلة', 'Recorded cash flows')}</h2>
            {(['revenue', 'expense'] as const).map((category) => (
              <div key={category}>
                <h3 className="mb-2 font-medium">{category === 'revenue' ? tr('الإيرادات', 'Revenue') : tr('المصروفات', 'Expenses')}</h3>
                {items[category].length === 0 && <p className="text-sm text-slate-600">{tr('لا توجد سجلات', 'No records')}</p>}
                <ul className="divide-y divide-slate-100">
                  {items[category].map((entry) => <li key={entry.id} className="flex justify-between gap-2 py-2"><span>{entry.name}<small className="block text-slate-600">{entry.date}</small></span><strong>{formatAmount(entry.amount, entry.currency)}</strong></li>)}
                </ul>
              </div>
            ))}
          </section>
        </div>
      )}
    </section>
  );
}
