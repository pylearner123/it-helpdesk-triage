import { useEffect, useState } from "react"
import { StatusBadge } from "@/components/status-badge"
import { Button } from "@/components/ui/button"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { api } from "@/lib/api"
import { formatDate, type ApprovalStatus, type Message, type Ticket } from "@/lib/types"
export function TicketsPage() {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [selected, setSelected] = useState<Ticket | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    api<Ticket[]>("/tickets").then(setTickets)
  }, [])
  async function open(ticket: Ticket) {
    setSelected(ticket)
    setMessages(await api<Message[]>(`/tickets/${ticket.id}/messages`))
  }
  async function setApproval(approval_status: ApprovalStatus) {
    if (!selected) return
    setSaving(true)
    try {
      const updated = await api<Ticket>(`/tickets/${selected.id}/approval`, {
        method: "PUT",
        body: JSON.stringify({ approval_status }),
      })
      setSelected(updated)
      setTickets(tickets.map((t) => (t.id === updated.id ? updated : t)))
    } finally {
      setSaving(false)
    }
  }
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Subject</TableHead>
            <TableHead>User</TableHead>
            <TableHead>Category</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Approval</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {tickets.map((ticket) => (
            <TableRow
              key={ticket.id}
              onClick={() => open(ticket)}
              data-state={ticket.id === selected?.id ? "selected" : undefined}
              className="cursor-pointer"
            >
              <TableCell className="max-w-40 truncate">{ticket.subject}</TableCell>
              <TableCell className="max-w-40 truncate">{ticket.customer_email}</TableCell>
              <TableCell>{ticket.category}</TableCell>
              <TableCell>
                <StatusBadge status={ticket.status} />
              </TableCell>
              <TableCell>
                <StatusBadge status={ticket.approval_status} />
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {selected ? (
        <div className="flex flex-col gap-3">
          <h2 className="font-medium">{selected.subject}</h2>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            {selected.proposed_action && (
              <span>
                Proposed action: <strong>{selected.proposed_action}</strong>
              </span>
            )}
            <StatusBadge status={selected.approval_status} />
          </div>
          <div className="flex gap-2">
            <Button
              size="sm"
              disabled={saving || selected.approval_status === "approved"}
              onClick={() => setApproval("approved")}
            >
              Approve
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={saving || selected.approval_status === "rejected"}
              onClick={() => setApproval("rejected")}
            >
              Reject
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={saving || selected.approval_status === "pending"}
              onClick={() => setApproval("pending")}
            >
              Reset
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">
            Approval records your decision only and does not execute any external action.
          </p>
          {messages.map((message) => (
            <div
              key={message.id}
              className={
                message.direction === "out"
                  ? "ml-10 rounded-lg bg-primary p-3 text-primary-foreground"
                  : "mr-10 rounded-lg border p-3"
              }
            >
              <p className="mb-1 text-xs opacity-70">
                {message.from_address}, {formatDate(message.created_at)}
              </p>
              <p className="text-sm whitespace-pre-wrap">{message.body}</p>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">Select a ticket to read the conversation.</p>
      )}
    </div>
  )
}