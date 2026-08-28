"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import {
  User,
  Mail,
  Phone,
  Building2,
  MapPin,
  Globe,
  Edit,
  Trash2,
  ArrowLeft,
  Users,
  DollarSign,
  Package,
  Calendar,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { useCustomer, useDeleteCustomer } from "@/features/crm/hooks"
import { CUSTOMER_STATUS_COLORS, CUSTOMER_TYPES, CRM_ROUTES } from "@/features/crm/constants"
import { cn, formatDate, formatCurrency } from "@/lib/utils"
import { ActivityList } from "./activity-list"
import { NoteList } from "./note-list"

interface CustomerDetailProps {
  id: string
}

export function CustomerDetail({ id }: CustomerDetailProps) {
  const router = useRouter()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const { data: customer, isLoading, isError } = useCustomer(id)
  const deleteMutation = useDeleteCustomer()

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        router.push(CRM_ROUTES.CUSTOMERS)
      },
    })
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <Skeleton className="h-8 w-48" />
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      </div>
    )
  }

  if (isError || !customer) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load customer details. Please try again.
      </div>
    )
  }

  const statusColor = CUSTOMER_STATUS_COLORS[customer.status] || "bg-gray-100 text-gray-700"
  const typeLabel = CUSTOMER_TYPES.find((t) => t.value === customer.customer_type)?.label || customer.customer_type
  const fullAddress = [customer.address_line1, customer.address_line2, customer.city, customer.state, customer.country, customer.postal_code]
    .filter(Boolean)
    .join(", ")

  const stats = [
    {
      label: "Total Orders",
      value: customer.opportunities?.length || 0,
      icon: Package,
    },
    {
      label: "Total Spend",
      value: formatCurrency(customer.opportunities?.reduce((acc, o) => acc + (o.value || 0), 0) || 0),
      icon: DollarSign,
    },
    {
      label: "Contacts",
      value: customer.contacts?.length || 0,
      icon: Users,
    },
    {
      label: "Member Since",
      value: formatDate(customer.created_at),
      icon: Calendar,
    },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push(CRM_ROUTES.CUSTOMERS)}
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold tracking-tight">{customer.display_name}</h1>
              <Badge className={cn("text-xs", statusColor)}>
                {customer.status}
              </Badge>
            </div>
            {customer.company_name && (
              <p className="text-muted-foreground">{customer.company_name}</p>
            )}
            <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <Badge variant="outline" className="text-xs">
                  {typeLabel}
                </Badge>
              </span>
              {customer.email && (
                <span className="flex items-center gap-1">
                  <Mail className="h-3 w-3" />
                  {customer.email}
                </span>
              )}
              {customer.phone && (
                <span className="flex items-center gap-1">
                  <Phone className="h-3 w-3" />
                  {customer.phone}
                </span>
              )}
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" asChild>
            <Link href={`${CRM_ROUTES.CUSTOMER_DETAIL(customer.id)}/edit`}>
              <Edit className="mr-2 h-4 w-4" />
              Edit
            </Link>
          </Button>
          <Button
            variant="destructive"
            onClick={() => setShowDeleteDialog(true)}
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </Button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <Card key={stat.label}>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  {stat.label}
                </CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stat.value}</div>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Details */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Contact Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-start gap-3">
              <Mail className="mt-0.5 h-4 w-4 text-muted-foreground" />
              <div>
                <p className="text-sm font-medium">Email</p>
                <p className="text-sm text-muted-foreground">{customer.email || "Not provided"}</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <Phone className="mt-0.5 h-4 w-4 text-muted-foreground" />
              <div>
                <p className="text-sm font-medium">Phone</p>
                <p className="text-sm text-muted-foreground">{customer.phone || "Not provided"}</p>
              </div>
            </div>
            {customer.website && (
              <div className="flex items-start gap-3">
                <Globe className="mt-0.5 h-4 w-4 text-muted-foreground" />
                <div>
                  <p className="text-sm font-medium">Website</p>
                  <a href={customer.website} target="_blank" rel="noopener noreferrer" className="text-sm text-primary hover:underline">
                    {customer.website}
                  </a>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Address</CardTitle>
          </CardHeader>
          <CardContent>
            {fullAddress ? (
              <div className="flex items-start gap-3">
                <MapPin className="mt-0.5 h-4 w-4 text-muted-foreground" />
                <div>
                  <p className="text-sm">{fullAddress}</p>
                  {customer.tax_id && (
                    <p className="text-sm text-muted-foreground">Tax ID: {customer.tax_id}</p>
                  )}
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No address provided</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="contacts">
        <TabsList>
          <TabsTrigger value="contacts">Contacts ({customer.contacts?.length || 0})</TabsTrigger>
          <TabsTrigger value="opportunities">Opportunities ({customer.opportunities?.length || 0})</TabsTrigger>
          <TabsTrigger value="activities">Activities</TabsTrigger>
          <TabsTrigger value="notes">Notes</TabsTrigger>
        </TabsList>
        <TabsContent value="contacts" className="space-y-4">
          {customer.contacts?.length === 0 ? (
            <div className="rounded-lg border border-dashed p-8 text-center text-muted-foreground">
              No contacts yet. Add your first contact.
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {customer.contacts?.map((contact) => (
                <Card key={contact.id}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-medium">
                          {contact.first_name} {contact.last_name}
                        </p>
                        {contact.job_title && (
                          <p className="text-sm text-muted-foreground">{contact.job_title}</p>
                        )}
                        {contact.email && (
                          <p className="text-sm text-muted-foreground">{contact.email}</p>
                        )}
                        {contact.phone && (
                          <p className="text-sm text-muted-foreground">{contact.phone}</p>
                        )}
                      </div>
                      {contact.is_primary && (
                        <Badge variant="outline" className="text-xs">
                          Primary
                        </Badge>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>
        <TabsContent value="opportunities" className="space-y-4">
          {customer.opportunities?.length === 0 ? (
            <div className="rounded-lg border border-dashed p-8 text-center text-muted-foreground">
              No opportunities yet.
            </div>
          ) : (
            <div className="space-y-2">
              {customer.opportunities?.map((opp) => (
                <div key={opp.id} className="flex items-center justify-between rounded-lg border p-4">
                  <div>
                    <p className="font-medium">{opp.name}</p>
                    <p className="text-sm text-muted-foreground">{opp.stage}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-medium">{formatCurrency(opp.value || 0)}</p>
                    <p className="text-sm text-muted-foreground">{opp.probability}% probability</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </TabsContent>
        <TabsContent value="activities">
          <ActivityList customerId={id} />
        </TabsContent>
        <TabsContent value="notes">
          <NoteList customerId={id} />
        </TabsContent>
      </Tabs>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Customer</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the customer
              and all associated data.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}