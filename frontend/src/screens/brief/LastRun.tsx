import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { fetchAutomationsLog } from '../../api';
import { Button, Skeleton, fmtWeek, icons } from '../../design';
import { DEMO_ALERTS } from '../../nav';
import type { AutomationRun } from '../../types';
import { plural } from '../ready/data';

/** The latest run in the n8n log (the log isn't sorted; ISO dates sort as strings). */
function latest(runs: AutomationRun[]): AutomationRun | null {
  return runs.reduce<AutomationRun | null>((best, r) => (!best || r.run_at > best.run_at ? r : best), null);
}

/** One quiet line: when the Slack alerts last went out, and what they were. */
export function LastRun({ onOpen }: { onOpen: () => void }) {
  const q = useQuery({ queryKey: ['automations'], queryFn: fetchAutomationsLog, placeholderData: keepPreviousData });
  const run = q.data ? latest(q.data) : null;
  const cs = run ? run.health_alerts ?? run.cs_alerts : undefined;

  return (
    <div className="brief-run" data-testid="brief-last-run">
      <span className="brief-run__label">Last alert run</span>
      {q.isLoading ? (
        <Skeleton width="40%" />
      ) : run ? (
        <>
          <span className="brief-run__when k-num" data-testid="last-run-date">{fmtWeek(run.run_at)}</span>
          <span className="k-num">
            {run.pql_alerts} sales {plural(run.pql_alerts, 'alert')}
            {cs !== undefined && <> · {cs} CS {plural(cs, 'alert')}</>}
            {' · '}{run.email_drafts} {plural(run.email_drafts, 'email')} drafted
          </span>
          {run.status === 'failed' && <span className="brief-run__fail">Failed</span>}
        </>
      ) : (
        // n8n off: the log can't be read or has no runs. Not an error for the rep, so one quiet label.
        <span className="k-mono brief-run__demo" data-testid="last-run-demo">{DEMO_ALERTS}</span>
      )}
      <Button variant="quiet" size="sm" iconAfter={<icons.ArrowRight small />} onClick={onOpen}>Automations</Button>
    </div>
  );
}
