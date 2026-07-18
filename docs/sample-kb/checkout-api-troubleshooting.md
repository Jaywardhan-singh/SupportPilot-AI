# SupportPilot Checkout API — Troubleshooting Guide

## Authentication errors (401 / 403)

If clients receive `401 Unauthorized` or `403 Forbidden`:

1. Verify the `Authorization: Bearer <token>` header is present.
2. Ensure the API key has the `checkout:write` scope.
3. Rotate expired keys in the Admin Console under **Settings → API Keys**.

Common exception: `AuthError: token expired`

## TimeoutException in checkout-api

Symptoms:
- Requests hang for > 30s
- Logs show `TimeoutException: upstream payment-gateway`

Mitigations:
1. Increase the payment gateway client timeout to 45s.
2. Enable circuit breaker after 5 consecutive failures.
3. Check network latency between `checkout-api` and `payment-gateway`.

## NullPointerException on order payloads

Validate that `order.items` is a non-empty array before calling `pricing.calculate()`.

Example fix:

```python
if not order.get("items"):
    raise ValidationError("order.items required")
```

## Rate limiting

HTTP 429 responses include `Retry-After`. Use exponential backoff starting at 250ms.
