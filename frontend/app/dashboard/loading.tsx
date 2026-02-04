import { Spinner } from "@/components/ui/Spinner";

export default function DashboardLoading() {
  return (
    <div className="flex min-h-[40vh] items-center justify-center p-6">
      <Spinner className="h-8 w-8" />
    </div>
  );
}
