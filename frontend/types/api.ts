
// Interfaces for API responses matching the backend API structure

export interface PaginatedResponse<T> {
    count: number;
    next: string | null;
    previous: string | null;
    results: T[];
}

export interface User {
    id: number;
    phone: number;
    full_name: string;
    address: string;
    is_staff: boolean;
    created_at: string;
}

export interface AuthTokens {
    access: string;
    refresh: string;
}

export interface AuthResponse {
    user: User;
    tokens: AuthTokens;
}

export interface UserAddress {
  id: string;
  label: string;
  recipient_name: string;
  recipient_phone: string;
  ward_or_area: string;
  street_address: string;
  landmark: string;
  is_default: boolean;
  created_at: string;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  image: string | null;
  display_order: number;
  is_active: boolean;
}

export interface ProductVariant {
  id: string;
  product: string;
  sku: string | null;
  unit_value: string;
  unit_type: string;
  pack_label: string;
  mrp: string;
  selling_price: string;
  stock_quantity: number;
  is_default: boolean;
  is_active: boolean;
  in_stock: boolean;
}

export interface ProductImage {
  id: string;
  product: string;
  image: string;
  alt_text: string;
  display_order: number;
}

export interface Product {
  id: string;
  category: string;
  category_name: string;
  name: string;
  brand: string;
  slug: string;
  description: string;
  image: string | null;
  images: ProductImage[];
  is_active: boolean;
  variants: ProductVariant[];
  created_at: string;
}

export interface OrderItem {
  id: string;
  variant: string;
  product_name: string;
  pack_label: string;
  unit_price: string;
  quantity: number;
  line_total: string;
}

export interface Order {
  id: string;
  order_number: string;
  recipient_name: string;
  recipient_phone: string;
  ward_or_area: string;
  delivery_address: string;
  landmark: string;
  delivery_notes: string;
  assigned_to: string | null;
  assigned_to_name: string | null;
  status: "pending" | "confirmed" | "packing" | "out_for_delivery" | "delivered" | "cancelled";
  status_display: string;
  payment_method: "cod" | "qr" | "khata";
  payment_method_display: string;
  payment_status: "unpaid" | "paid" | "credit";
  subtotal: string;
  delivery_fee: string;
  total_amount: string;
  delivered_at: string | null;
  cancelled_at: string | null;
  cancellation_reason: string;
  items: OrderItem[];
  created_at: string;
  updated_at: string;
}
