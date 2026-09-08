import { z } from "zod"

// ===== Auth Validations =====
export const emailSchema = z
  .string()
  .min(1, "Email is required")
  .email("Invalid email address")

export const passwordSchema = z
  .string()
  .min(8, "Password must be at least 8 characters")
  .regex(/[A-Z]/, "Password must contain at least one uppercase letter")
  .regex(/[a-z]/, "Password must contain at least one lowercase letter")
  .regex(/[0-9]/, "Password must contain at least one number")
  .regex(/[^A-Za-z0-9]/, "Password must contain at least one special character")

export const phoneSchema = z
  .string()
  .regex(/^\+[1-9]\d{6,14}$/, "Phone number must be in valid E.164 format")

export const urlSchema = z.string().url("Invalid URL")

export const uuidSchema = z.string().uuid("Invalid ID format")

// ===== Common Schemas =====
export const paginationSchema = z.object({
  page: z.number().int().positive().default(1),
  pageSize: z.number().int().positive().max(100).default(20),
})

export const idParamSchema = z.object({
  id: uuidSchema,
})

// ===== Auth Form Schemas =====
export const loginSchema = z.object({
  identifier: z.string().min(1, "Email or phone is required"),
  password: z.string().min(1, "Password is required"),
})

export const registerSchema = z
  .object({
    email: emailSchema.optional(),
    phone_number: phoneSchema.optional(),
    password: passwordSchema,
    full_name: z.string().min(1, "Full name is required"),
    confirm_password: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  })
  .refine((data) => data.email || data.phone_number, {
    message: "Either email or phone number is required",
    path: ["email"],
  })

export const forgotPasswordSchema = z.object({
  identifier: z.string().min(1, "Email or phone is required"),
})

export const resetPasswordSchema = z
  .object({
    token: z.string().min(1, "Reset token is required"),
    new_password: passwordSchema,
    confirm_password: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  })

// ===== Organization Schemas =====
export const createOrganizationSchema = z.object({
  name: z.string().min(2, "Organization name must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters").optional(),
  description: z.string().optional(),
})

// ===== Catalog Schemas =====
export const createProductSchema = z.object({
  name: z.string().min(2, "Product name must be at least 2 characters"),
  sku: z.string().min(1, "SKU is required"),
  price: z.number().positive("Price must be positive"),
  category_id: z.string().uuid("Invalid category ID").optional(),
  description: z.string().optional(),
})

// ===== Sales Schemas =====
export const createOrderSchema = z.object({
  customer_id: z.string().uuid("Invalid customer ID"),
  items: z.array(
    z.object({
      product_id: z.string().uuid("Invalid product ID"),
      quantity: z.number().int().positive("Quantity must be positive"),
      unit_price: z.number().positive("Unit price must be positive"),
    })
  ).min(1, "At least one item is required"),
  shipping_address: z.object({
    line1: z.string().optional(),
    line2: z.string().optional(),
    city: z.string().optional(),
    state: z.string().optional(),
    country: z.string().optional(),
    postal_code: z.string().optional(),
  }).optional(),
})

// ===== Finance Schemas =====
export const createInvoiceSchema = z.object({
  order_id: z.string().uuid("Invalid order ID"),
  due_date: z.string().datetime("Invalid due date").optional(),
  notes: z.string().optional(),
})

// ===== AI Schemas =====
export const chatMessageSchema = z.object({
  message: z.string().min(1, "Message is required"),
  conversation_id: z.string().uuid("Invalid conversation ID").optional(),
  stream: z.boolean().default(false),
})

export const querySchema = z.object({
  query: z.string().min(1, "Query is required"),
  context: z.record(z.unknown()).optional(),
})
