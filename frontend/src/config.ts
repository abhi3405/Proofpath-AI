// Business details shown on the legal/contact pages. Set these in Vercel > Settings > Environment Variables (they start with VITE_).
const env = (import.meta as any).env || {}
export const BUSINESS_NAME: string = env.VITE_BUSINESS_NAME || 'ProofPath AI'
export const CONTACT_EMAIL: string = env.VITE_CONTACT_EMAIL || ''
export const CONTACT_PHONE: string = env.VITE_CONTACT_PHONE || ''
export const BUSINESS_ADDRESS: string = env.VITE_BUSINESS_ADDRESS || ''
export const UPDATED = '10 December 2026'
