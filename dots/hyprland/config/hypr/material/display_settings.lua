-- Overlay only scale on existing monitor rules; retain resolution, position and extras.
local original = hl.monitor
local rules, scales = {}, {}
local path = (os.getenv("XDG_STATE_HOME") or os.getenv("HOME") .. "/.local/state") .. "/homelet/display-scales.conf"
local file = io.open(path, "r")
if file then
  for line in file:lines() do
    local name, value = line:match("^([%w_.:%-]+) ([%d.]+)$")
    value = tonumber(value)
    if name and value and value >= 0.75 and value <= 3 then scales[name] = value end
  end
  file:close()
end
local function copy(t)
  local result = {}
  for k, v in pairs(t) do result[k] = v end
  return result
end
hl.monitor = function(rule)
  rules[rule.output or ""] = copy(rule)
  local adjusted = copy(rule)
  if scales[rule.output] then adjusted.scale = scales[rule.output] end
  return original(adjusted)
end
_G.homelet_set_scale = function(name, value)
  assert(type(name) == "string" and name:match("^[%w_.:%-]+$"), "Invalid output")
  assert(type(value) == "number" and value >= 0.75 and value <= 3, "Invalid scale")
  local rule = copy(rules[name] or rules[""] or {})
  rule.output, rule.scale = name, value
  if not rules[name] then
    local monitor = hl.get_monitor(name)
    if monitor then
      rule.mode = string.format("%dx%d@%.3f", monitor.width, monitor.height, monitor.refresh_rate)
      rule.position = string.format("%dx%d", monitor.x, monitor.y)
      rule.transform = monitor.transform
    end
  end
  original(rule)
end
-- Named overrides for displays which only had the generic fallback rule.
return function()
  for name, value in pairs(scales) do
    if not rules[name] then
      local rule = copy(rules[""] or {})
      rule.output, rule.scale = name, value
      original(rule)
    end
  end
end
