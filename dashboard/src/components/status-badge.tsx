import { Badge } from "@/components/ui/badge"
export function StatusBadge({ status }: { status: string }) {
  const urgent = status === "escalated" || status === "failed" || status === "rejected"
  return <Badge variant={urgent ? "default" : "outline"}>{status}</Badge>
}