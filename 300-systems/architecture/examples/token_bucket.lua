-- One Redis key, server-clock refill, RESP2-safe decimal results.
-- Contract: rate and capacity <= 1e9, refill horizon <= 86400 seconds.
local function positive(value)
    local n = tonumber(value)
    if not n or n ~= n or n == math.huge or n == -math.huge or n <= 0 then
        return nil
    end
    return n
end
local rate = positive(ARGV[1])
local capacity = positive(ARGV[2])
local cost = positive(ARGV[3])
if #KEYS ~= 1 or #ARGV ~= 3 or not rate or not capacity or not cost
    or rate > 1e9 or capacity > 1e9 or cost > capacity
    or capacity / rate > 86400 then
    return redis.error_reply('invalid bounded bucket policy or cost')
end
local key = KEYS[1]
local stamp = redis.call('TIME')
local now = tonumber(stamp[1]) + tonumber(stamp[2]) / 1000000
local tokens = capacity
local last = now
if redis.call('EXISTS', key) == 1 then
    local state = redis.call('HMGET', key, 'tokens', 'last', 'rate', 'capacity')
    tokens = tonumber(state[1])
    last = tonumber(state[2])
    if not tokens or not last or tokens ~= tokens or last ~= last
        or tokens < 0 or tokens > capacity or last < 0 or last == math.huge
        or last == -math.huge or tonumber(state[3]) ~= rate
        or tonumber(state[4]) ~= capacity then
        return redis.error_reply('invalid state or changed policy; reconcile before migration')
    end
end
-- A backwards server clock freezes refill until the recorded time is reached.
now = math.max(now, last)
tokens = math.min(capacity, tokens + (now - last) * rate)
local allowed = 0
local wait = 0
if tokens >= cost then
    tokens = tokens - cost
    allowed = 1
else
    wait = (cost - tokens) / rate
end
redis.call('HSET', key, 'tokens', string.format('%.17g', tokens),
    'last', string.format('%.17g', now), 'rate', ARGV[1], 'capacity', ARGV[2])
-- Deleting an idle bucket is safe only after even an empty bucket refills.
redis.call('PEXPIRE', key, math.max(1000, math.ceil(capacity / rate * 1000)))
return {allowed, string.format('%.17g', tokens), string.format('%.17g', wait)}
