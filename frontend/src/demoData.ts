export const categories = [
  { slug: 'dentists', displayName: 'Dentists', icon: '✦', color: 'bg-indigo-50 text-indigo-700' },
  { slug: 'gyms', displayName: 'Gyms', icon: '↗', color: 'bg-emerald-50 text-emerald-700' },
  { slug: 'pharmacies', displayName: 'Pharmacies', icon: '＋', color: 'bg-amber-50 text-amber-700' },
  { slug: 'salons', displayName: 'Salons', icon: '✧', color: 'bg-fuchsia-50 text-fuchsia-700' },
  { slug: 'restaurants', displayName: 'Restaurants', icon: '◒', color: 'bg-orange-50 text-orange-700' },
]

export const merchants = [
  { id: 'demo_merchant_meera', name: "Dr. Meera's Dental Clinic", owner: 'Meera', city: 'Delhi', category: 'Dentists', categorySlug: 'dentists', signal: 'Engaged recently', icon: 'DM' },
  { id: 'demo_merchant_aarav', name: 'Aarav Strength Studio', owner: 'Aarav', city: 'Bengaluru', category: 'Gyms', categorySlug: 'gyms', signal: 'Needs a nudge', icon: 'AS' },
  { id: 'demo_merchant_nina', name: 'Nina Salon & Skin', owner: 'Nina', city: 'Mumbai', category: 'Salons', categorySlug: 'salons', signal: 'Profile improving', icon: 'NS' },
]

export const customers = [
  { id: 'demo_customer_priya', name: 'Priya', merchantId: 'demo_merchant_meera', state: 'Lapsed soft', consent: 'Recall reminders', lastVisit: '12 May 2026' },
  { id: 'demo_customer_rohan', name: 'Rohan', merchantId: 'demo_merchant_aarav', state: 'Active', consent: 'Appointment reminders', lastVisit: '02 Jun 2026' },
  { id: 'demo_customer_ananya', name: 'Ananya', merchantId: 'demo_merchant_nina', state: 'Returning', consent: 'Promotional offers', lastVisit: '29 May 2026' },
]

export const triggers = [
  { id: 'demo_trigger_research', kind: 'research_digest', label: 'Research digest', scope: 'merchant', merchantId: 'demo_merchant_meera' },
  { id: 'demo_trigger_curious', kind: 'curious_ask_due', label: 'Curious ask due', scope: 'merchant', merchantId: 'demo_merchant_aarav' },
  { id: 'demo_trigger_recall', kind: 'recall_due', label: 'Recall reminder', scope: 'customer', merchantId: 'demo_merchant_meera', customerId: 'demo_customer_priya' },
]

export const buildContextPayloads = (merchantId: string, customerId: string | undefined, trigger: typeof triggers[number]) => {
  const merchant = merchants.find((item) => item.id === merchantId) ?? merchants[0]
  const customer = customers.find((item) => item.id === customerId)
  const category = categories.find((item) => item.slug === merchant.categorySlug) ?? categories[0]
  const now = new Date().toISOString()
  const categoryPayload = { scope: 'category', context_id: category.slug, version: 1, payload: { slug: category.slug, display_name: category.displayName, digest: [{ title: 'Synthetic insight for demo', source: 'Vera playground' }] }, delivered_at: now }
  const merchantPayload = { scope: 'merchant', context_id: merchant.id, version: 1, payload: { merchant_id: merchant.id, category_slug: category.slug, identity: { owner_first_name: merchant.owner, name: merchant.name, city: merchant.city }, offers: [] }, delivered_at: now }
  const customerPayload = customer ? { scope: 'customer', context_id: customer.id, version: 1, payload: { customer_id: customer.id, merchant_id: merchant.id, identity: { name: customer.name }, preferences: { reminder_opt_in: true }, consent: { scope: ['recall_reminders', 'appointment_reminders', 'promotional_offers'] } }, delivered_at: now } : null
  const triggerPayload = { scope: 'trigger', context_id: trigger.id, version: 1, payload: { id: trigger.id, scope: trigger.scope, kind: trigger.kind, merchant_id: merchant.id, customer_id: customer?.id ?? null, suppression_key: `demo:${trigger.id}`, payload: {}, expires_at: '2030-01-01T00:00:00Z' }, delivered_at: now }
  return { categoryPayload, merchantPayload, customerPayload, triggerPayload, now }
}
