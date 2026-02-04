"use client";

import { useState, useCallback, useEffect } from "react";
import { AppHeader } from "@/components/layout/AppHeader";
import { Breadcrumbs } from "@/components/ui/Breadcrumbs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { graphql, ApiClientError } from "@/lib/api";
import { useTenant } from "@/context/TenantContext";

const WORKFLOW_DEFS_QUERY = `
  query WorkflowDefinitions($key: String, $isActive: Boolean) {
    workflowDefinitions(key: $key, isActive: $isActive) {
      id
      key
      name
      version
      isActive
      createdAt
    }
  }
`;

type WorkflowDef = {
  id: string;
  key: string;
  name: string;
  version: number;
  isActive: boolean;
  createdAt: string;
};

export default function WorkflowsPage() {
  const { tenantSlug } = useTenant();
  const [defs, setDefs] = useState<WorkflowDef[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchDefs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await graphql<{ workflowDefinitions: WorkflowDef[] }>(
        WORKFLOW_DEFS_QUERY,
        { isActive: true },
        tenantSlug
      );
      setDefs(res?.workflowDefinitions ?? []);
    } catch (e) {
      setError(e instanceof ApiClientError ? e.message : String(e));
      setDefs(null);
    } finally {
      setLoading(false);
    }
  }, [tenantSlug]);

  useEffect(() => {
    fetchDefs();
  }, [fetchDefs]);

  return (
    <>
      <AppHeader title="Workflows" description="Sales order → invoice and other flows" />
      <div className="flex-1 space-y-8 p-8">
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Workflows" }]} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Workflow definitions</CardTitle>
            <p className="mt-1 text-sm text-slate-500">
              Active workflows for this organization. Start a workflow on an entity (e.g. sales_order on a transaction) via GraphQL mutations.
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <Button variant="primary" size="sm" onClick={fetchDefs} loading={loading}>
              Refresh
            </Button>
            {error && <Alert variant="error">{error}</Alert>}
            {defs?.length === 0 && !loading && (
              <p className="rounded-2xl border border-slate-200 bg-slate-50/50 px-6 py-8 text-center text-sm text-slate-600">
                No workflow definitions. The sales_order workflow is created when you first start it (e.g. via API).
              </p>
            )}
            {defs && defs.length > 0 && (
              <div className="grid gap-4 sm:grid-cols-2">
                {defs.map((d) => (
                  <Card key={d.id} className="border-slate-200">
                    <CardHeader className="pb-2">
                      <CardTitle className="flex items-center justify-between text-base">
                        {d.name}
                        <Badge variant={d.isActive ? "success" : "neutral"}>
                          v{d.version}
                        </Badge>
                      </CardTitle>
                      <p className="text-xs font-mono text-slate-500">{d.key}</p>
                    </CardHeader>
                    <CardContent className="text-xs text-slate-500">
                      Start via GraphQL: startWorkflow(input: &#123; workflowName: &quot;{d.key}&quot;, entityType: &quot;transaction&quot;, entityId: &quot;&lt;uuid&gt;&quot; &#125;)
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
