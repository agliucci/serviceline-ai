# Stripe setup

API version `2025-10-29.clover`. Use **Billing Meters**, not deprecated usage records.

1. Test mode keys first.  
2. Create a product, monthly base price, and a meter whose `event_name` matches `STRIPE_METER_EVENT_NAME`.  
3. Put price id and meter event name in env — never in source.  
4. Webhook: `checkout.session.completed`, `customer.subscription.*`, `invoice.paid`, `invoice.payment_failed`.  
5. Meter event `identifier` = `usage_records.id`.  
6. Customer Portal for cancel/reactivate. Cancellation does not delete tenant data.
