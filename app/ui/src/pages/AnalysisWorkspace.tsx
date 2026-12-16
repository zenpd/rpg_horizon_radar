import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle, Archive, BellRing, BookOpen, Briefcase, CheckCircle2, ClipboardCheck, Eye,
  Lightbulb, Landmark, LayoutGrid, LineChart, MessageCircleQuestion, Share2, Target, Users, XCircle,
} from "lucide-react";

import { usePageMeta } from "../context/PageMetaContext";
import { useApp } from "../radar/state";
import Home from "../radar/pages/Home";
import Book from "../radar/pages/Book";
import FollowUp from "../radar/pages/FollowUp";
import { AskRadar, Competitors, Market, RivalDeals } from "../radar/pages/Explore";
import { Theses, Watched, WatchRules } from "../radar/pages/Settings";
import { decideOpportunity, getCompanyProfile, getEscalationBrief, getOpportunities, getSignals } from "../services/api";
import SignalCard from "../components/SignalCard";
import EscalationBriefView from "../components/EscalationBrief";
import ScoreBadge from "../components/ScoreBadge";
import type { CompanyProfile, EscalationBrief, OpportunityFinding, SignalClusterSummary } from "../types";
import { CO_TO_CODE } from "../radar/companyCodes";

type TabKey = "swot" | "profile" | "opps" | "book" | "follow" | "board" | "ripple" | "comp" | "fin" | "deals" | "ask" | "thesis" | "trig" | "watched";

const TABS: { key: TabKey; label: string; icon: typeof LayoutGrid }[] = [
  { key: "swot", label: "SWOT", icon: LayoutGrid },
  { key: "profile", label: "Company Profile", icon: Landmark },
  { key: "opps", label: "Opportunity Findings", icon: Lightbulb },
  { key: "book", label: "Deep-dive book", icon: BookOpen },
  { key: "follow", label: "Follow-up", icon: ClipboardCheck },
  { key: "board", label: "Signal board", icon: Archive },
  { key: "ripple", label: "Ripple effect", icon: Share2 },
  { key: "comp", label: "Competitors", icon: Users },
  { key: "fin", label: "Market performance", icon: LineChart },
  { key: "deals", label: "Rival deals", icon: Briefcase },
  { key: "ask", label: "Ask Radar", icon: MessageCircleQuestion },
  { key: "thesis", label: "Acquisition theses", icon: Target },
  { key: "trig", label: "Watch rules", icon: BellRing },
  { key: "watched", label: "Watched companies", icon: Eye },
];

function SignalBoardTab({ code }: { code: string }) {
  const [signals, setSignals] = useState<SignalClusterSummary[]>([]);
  const [status, setStatus] = useState<"live" | "under_evaluation">("live");

  useEffect(() => {
    getSignals({ subsidiary: code, status }).then(setSignals).catch(() => setSignals([]));
  }, [code, status]);

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {(["live", "under_evaluation"] as const).map((s) => (
          <button key={s} type="button" onClick={() => setStatus(s)}
            className={`btn btn-sm ${status === s ? "btn-restricted" : "btn-secondary"}`}>
            {s === "live" ? "Live" : "Under Evaluation"}
          </button>
        ))}
      </div>
      {signals.length === 0 ? (
        <div className="card p-8 text-center text-sm text-gray-500">No {status === "live" ? "live" : "under-evaluation"} signals for this subsidiary.</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {signals.map((s) => <SignalCard key={s.id} signal={s} />)}
        </div>
      )}
    </div>
  );
}

function CompanyProfileCard({ profile }: { profile: CompanyProfile }) {
  const FIELDS: { label: string; value: string }[] = [
    { label: "Market reaction (heuristic, directional only)", value: profile.market_reaction },
    { label: "Brand / integration stance (heuristic)", value: profile.integration_stance },
    { label: "Likely deal structure (heuristic)", value: profile.deal_structure_hint },
    { label: "Regulatory note", value: profile.regulatory_note },
  ];
  return (
    <div className="p-5 space-y-4">
      <div>
        <span
          className={`text-[10px] font-semibold uppercase tracking-wide rounded-full px-2 py-0.5 ${
            profile.listing_status === "public"
              ? "bg-blue-50 text-blue-700 ring-1 ring-blue-200"
              : "bg-gray-100 text-gray-600 ring-1 ring-gray-200"
          }`}
        >
          {profile.listing_label}
        </span>
        <p className="text-xs text-slate-500 leading-relaxed mt-1.5">{profile.listing_detail}</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {FIELDS.map((f) => (
          <div key={f.label} className="rounded-xl border border-gray-100 bg-gray-50/60 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 mb-1">{f.label}</p>
            <p className="text-xs text-slate-700 leading-relaxed">{f.value}</p>
          </div>
        ))}
      </div>
      <div className="flex items-start gap-2 border-t border-amber-200 bg-amber-50 -mx-5 -mb-5 px-5 py-3 mt-2">
        <AlertTriangle size={14} className="text-amber-700 shrink-0 mt-0.5" />
        <p className="text-[11px] text-amber-700 leading-relaxed">{profile.disclaimer}</p>
      </div>
    </div>
  );
}

function CompanyProfileTab({ code }: { code: string }) {
  const [signals, setSignals] = useState<SignalClusterSummary[]>([]);
  const [profiles, setProfiles] = useState<Record<number, CompanyProfile>>({});

  useEffect(() => {
    Promise.all([
      getSignals({ subsidiary: code, status: "under_evaluation" }),
      getSignals({ subsidiary: code, status: "live" }),
    ]).then(async ([underEval, live]) => {
      const all = [...underEval, ...live];
      setSignals(all);
      const entries = await Promise.all(
        all.map(async (s) => [s.id, await getCompanyProfile(s.id).catch(() => null)] as const)
      );
      setProfiles(Object.fromEntries(entries.filter(([, p]) => p) as [number, CompanyProfile][]));
    }).catch(() => setSignals([]));
  }, [code]);

  if (signals.length === 0) {
    return (
      <div className="card p-8 text-center text-sm text-gray-500">
        No signals for this subsidiary yet — a company profile appears for every live or under-evaluation signal.
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {signals.map((s) => (
        <div key={s.id} className="card overflow-hidden">
          <div className="flex items-center justify-between border-b border-gray-100 px-5 py-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">{s.entity_name}</h3>
              <p className="text-xs text-slate-500 mt-0.5">{s.entity_sectors.join(" · ") || "Sector not tagged"}</p>
            </div>
            <ScoreBadge score={s.score} />
          </div>
          {profiles[s.id] ? <CompanyProfileCard profile={profiles[s.id]} /> : <p className="text-xs text-gray-400 px-5 py-4">Loading…</p>}
        </div>
      ))}
    </div>
  );
}

function OpportunityFindingCard({ finding, onDecide }: { finding: OpportunityFinding; onDecide: (status: "kept" | "dismissed") => void }) {
  const isThreat = finding.kind === "threat";
  return (
    <div className="card p-5 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <span
          className={`text-[10px] font-semibold uppercase tracking-wide rounded-full px-2 py-0.5 ${
            isThreat ? "bg-rose-50 text-rose-700 ring-1 ring-rose-200" : "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
          }`}
        >
          {isThreat ? "Threat" : "Opportunity"}
        </span>
        <span className="text-[11px] text-gray-400">impact {finding.impact} · urgency {finding.urgency}</span>
      </div>
      <div>
        <h3 className="text-sm font-semibold text-slate-900">{finding.title}</h3>
        <p className="text-xs text-slate-600 leading-relaxed mt-1">{finding.summary}</p>
      </div>
      <div className="rounded-xl border border-gray-100 bg-gray-50/60 p-3 space-y-1.5">
        <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          {finding.swot_ref ? `Affects SWOT item ${finding.swot_ref}` : "New — not yet on the SWOT"}
        </p>
        {finding.swot_text && <p className="text-xs text-slate-500 italic">"{finding.swot_text}"</p>}
        <p className="text-xs text-slate-700">{finding.effect}</p>
      </div>
      <div className="rounded-xl border border-zen-100 bg-zen-50/60 p-3">
        <p className="text-[11px] font-semibold uppercase tracking-wide text-zen-700 mb-1">Suggested next step</p>
        <p className="text-xs text-slate-700">{finding.action}</p>
      </div>
      {finding.evidence.length > 0 && (
        <div className="space-y-1">
          {finding.evidence.map((e, i) => (
            <div key={i} className="text-[11px] text-gray-500 flex items-center gap-1.5 flex-wrap">
              <span className="font-semibold text-gray-600">{e.source}</span>
              {e.date && <span>· {e.date}</span>}
              {e.url ? <a href={e.url} target="_blank" rel="noreferrer" className="text-zen-700 hover:underline truncate">{e.text}</a> : <span className="truncate">{e.text}</span>}
            </div>
          ))}
        </div>
      )}
      {finding.status === "new" ? (
        <div className="flex gap-2 pt-1">
          <button type="button" onClick={() => onDecide("kept")} className="btn btn-restricted btn-sm">
            <CheckCircle2 size={13} /> Keep
          </button>
          <button type="button" onClick={() => onDecide("dismissed")} className="btn btn-secondary btn-sm">
            <XCircle size={13} /> Dismiss
          </button>
        </div>
      ) : (
        <p className="text-[11px] text-gray-400 pt-1">{finding.status === "kept" ? "Kept" : "Dismissed"} by {finding.decided_by}</p>
      )}
    </div>
  );
}

function OpportunityFindingsTab({ code }: { code: string }) {
  const [status, setStatus] = useState<"new" | "kept" | "dismissed">("new");
  const [findings, setFindings] = useState<OpportunityFinding[]>([]);

  const load = () => getOpportunities(code, status).then(setFindings).catch(() => setFindings([]));
  useEffect(() => { load(); }, [code, status]);

  const decide = (id: number, next: "kept" | "dismissed") => {
    decideOpportunity(id, next).then(() => setFindings((f) => f.filter((x) => x.id !== id))).catch(() => undefined);
  };

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {(["new", "kept", "dismissed"] as const).map((s) => (
          <button key={s} type="button" onClick={() => setStatus(s)}
            className={`btn btn-sm ${status === s ? "btn-restricted" : "btn-secondary"}`}>
            {s === "new" ? "New" : s === "kept" ? "Kept" : "Dismissed"}
          </button>
        ))}
      </div>
      {findings.length === 0 ? (
        <div className="card p-8 text-center text-sm text-gray-500">
          No {status} findings for this subsidiary. The Opportunity Analyst runs daily on real, admin-approved watched companies.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {findings.map((f) => <OpportunityFindingCard key={f.id} finding={f} onDecide={(s) => decide(f.id, s)} />)}
        </div>
      )}
    </div>
  );
}

function RippleEffectTab({ code }: { code: string }) {
  const [signals, setSignals] = useState<SignalClusterSummary[]>([]);
  const [briefs, setBriefs] = useState<Record<number, EscalationBrief>>({});

  useEffect(() => {
    getSignals({ subsidiary: code, status: "under_evaluation" }).then(async (list) => {
      setSignals(list);
      const entries = await Promise.all(list.map(async (s) => [s.id, await getEscalationBrief(s.id).catch(() => null)] as const));
      setBriefs(Object.fromEntries(entries.filter(([, b]) => b) as [number, EscalationBrief][]));
    }).catch(() => setSignals([]));
  }, [code]);

  if (signals.length === 0) {
    return <div className="card p-8 text-center text-sm text-gray-500">No escalated signal for this subsidiary yet — ripple effects appear once a signal is marked under evaluation on the Signal board.</div>;
  }

  return (
    <div className="space-y-6">
      {signals.map((s) => (
        <div key={s.id}>
          <h3 className="text-sm font-semibold text-gray-900 mb-2">{s.entity_name}</h3>
          {briefs[s.id] ? <EscalationBriefView brief={briefs[s.id]} entityName={s.entity_name} /> : <p className="text-xs text-gray-400">Loading escalation brief…</p>}
        </div>
      ))}
    </div>
  );
}

export default function AnalysisWorkspace() {
  const { company: encoded } = useParams<{ company: string }>();
  const company = decodeURIComponent(encoded || "");
  const app = useApp();
  const navigate = useNavigate();
  const [tab, setTab] = useState<TabKey>("swot");

  usePageMeta(`Deep dive · ${company}`, "Everything needed to decide — SWOT, dossier, research tools and ripple effect, in one place.");

  useEffect(() => {
    if (company) app.setScope(company);
  }, [company]);

  const code = CO_TO_CODE[company];

  if (!code) {
    return (
      <div className="card p-8 text-center">
        <p className="text-sm text-gray-500">Unknown subsidiary "{company}".</p>
        <button type="button" onClick={() => navigate("/dashboard")} className="btn btn-secondary btn-sm mt-3">Back to dashboard</button>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-1.5 border-b border-gray-100 pb-3">
        {TABS.map(({ key, label, icon: Icon }) => (
          <button key={key} type="button" onClick={() => setTab(key)}
            className={`inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full transition-colors ${
              tab === key ? "bg-zen-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}>
            <Icon size={13} /> {label}
          </button>
        ))}
      </div>

      <div>
        {tab === "swot" && <Home />}
        {tab === "profile" && <CompanyProfileTab code={code} />}
        {tab === "opps" && <OpportunityFindingsTab code={code} />}
        {tab === "book" && <Book />}
        {tab === "follow" && <FollowUp />}
        {tab === "board" && <SignalBoardTab code={code} />}
        {tab === "ripple" && <RippleEffectTab code={code} />}
        {tab === "comp" && <Competitors />}
        {tab === "fin" && <Market />}
        {tab === "deals" && <RivalDeals />}
        {tab === "ask" && <AskRadar />}
        {tab === "thesis" && <Theses />}
        {tab === "trig" && <WatchRules />}
        {tab === "watched" && <Watched />}
      </div>
    </div>
  );
}
