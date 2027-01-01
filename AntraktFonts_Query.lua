-- Pure queries. No frame hooks, selection writes or caches of player text.
local _, ns = ...
local api, pages = AntraktFonts, ns.pages
local catalog = api.GetCatalog()
local byID, byPath = {}, {}
local function canRead(value)
    return (not canaccessvalue or canaccessvalue(value) == true)
        and (not issecretvalue or issecretvalue(value) == false)
        and (type(value) ~= "table" or not canaccesstable or canaccesstable(value) == true)
end
local function readable(value)
    local ok, allowed = pcall(canRead, value)
    return ok and allowed == true
end
local function pathKey(value)
    return value:gsub("/", "\\"):lower()
end
local function index(face)
    byID[face.id], byPath[pathKey(face.path)] = face, face.id
    for _, alias in ipairs(face.aliases or {}) do byPath[pathKey(alias)] = face.id end
end
for _, face in ipairs(catalog.fonts) do index(face) end
index(catalog.baseline)
for _, addon in ipairs({"StatsPro", "DoYouNeedIt"}) do
    byPath[pathKey("Interface\\AddOns\\" .. addon .. "\\fonts\\AntraktUISans.ttf")] = catalog.baseline.id
end

function api.GetFontID(value)
    if not readable(value) or type(value) ~= "string" or #value > 512 then return nil end
    return byID[value] and value or byPath[pathKey(value)]
end
local function lookup(value)
    return byID[api.GetFontID(value)]
end
local localeFields = {
    enUS="latin", deDE="latin", esES="latin", esMX="latin", frFR="latin", itIT="latin", ptBR="latin",
    ruRU="cyrillic", koKR="hangul", zhCN="hans", zhTW="hant", jaJP="japanese",
}
local function supports(face, locale)
    if locale == "enGB" then locale = "enUS" end
    local field = localeFields[locale]
    if not face or not field then return nil end
    if face.region and (locale == "zhCN" or locale == "zhTW") and face.region ~= locale then return false end
    if field == "latin" and face.latinLocales then return face.latinLocales[locale] == true end
    return face[field]
end
function api.SupportsLocale(value, locale)
    if not readable(locale) or type(locale) ~= "string" then return nil end
    return supports(lookup(value), locale)
end

-- Decode one Unicode scalar. A malformed sequence never means a known missing glyph.
local function decode(text, i)
    local lead = text:byte(i)
    if lead < 128 then return lead, i+1 end
    if lead < 194 or lead > 244 then return nil end
    local n = lead < 224 and 1 or lead < 240 and 2 or 3
    local code = lead % (2 ^ (6-n))
    for j = 1, n do
        local b = text:byte(i+j)
        if not b or b < 128 or b > 191 then return nil end
        code = code * 64 + b - 128
    end
    if n == 2 and code < 2048 or n == 3 and code < 65536
        or code >= 55296 and code <= 57343 or code > 1114111 then return nil end
    return code, i+n+1
end
local function supportsText(face, text)
    if not face or not readable(text) or type(text) ~= "string" or #text > 4096
        or text:find("|K", 1, true) then return nil end
    local map, missing, i = pages[face.id], nil, 1
    while i <= #text do
        local code
        code, i = decode(text, i)
        if not code then return nil end
        if code ~= 10 and code ~= 13 and code ~= 9 and not missing then
            local page = map[math.floor(code / 256)]
            local digit = math.floor(code % 256 / 4) + 1
            if not page or math.floor(tonumber(page:sub(digit, digit), 16) / 2^(code % 4)) % 2 == 0 then
                missing = code
            end
        end
    end
    return missing == nil, missing
end
function api.SupportsText(value, text)
    return supportsText(lookup(value), text)
end

local function matches(face, role)
    local t = face.traits
    if role == nil or role == "all" or role == t.style then return true end
    if role == "timer" then return t.equalDigits end
    if role == "hud" then return t.equalDigits and t.digitWidth <= 560 and t.style ~= "display" end
    if role == "heading" then return t.bold or t.style == "display" end
    if role == "caption" then return t.caption end
    if role == "bold" then return t.bold end
    if role == "mixed" then return face.latin and face.cyrillic and (face.hans or face.hant or t.fullHangul) end
    return false
end

-- Returns stable IDs, never mutable shared records. Intended for opening a menu, not a render loop.
function api.FindFonts(locale, role, sample, query)
    local ids = {}
    if not readable(locale) or not readable(role) or not readable(query) or not readable(sample)
        or query ~= nil and (type(query) ~= "string" or #query > 128) then return ids end
    query = query and query:lower()
    local function consider(face)
        if (locale == nil or supports(face, locale)) and matches(face, role)
            and (not query or face.name:lower():find(query, 1, true) or face.id:find(query, 1, true))
            and (sample == nil or supportsText(face, sample)) then
            ids[#ids+1] = face.id
        end
    end
    for _, face in ipairs(catalog.fonts) do consider(face) end
    consider(catalog.baseline)
    return ids
end

-- Resolve only this label. Keep the saved preference; callers still verify actual font loading.
function api.ResolveFont(preferred, text, locale)
    if not readable(locale) or not readable(text) or not readable(preferred) then return nil end
    local function eligible(face)
        if not face or locale ~= nil and not supports(face, locale) then return false end
        return supportsText(face, text)
    end
    -- A nil coverage result means the text cannot be evaluated for any face.
    local selected = lookup(preferred)
    local ok = eligible(selected)
    if ok == nil then return nil end
    if ok then return selected.path, selected.id end
    if selected ~= catalog.baseline then
        ok = eligible(catalog.baseline)
        if ok == nil then return nil end
        if ok then return catalog.baseline.path, catalog.baseline.id end
    end
    for _, face in ipairs(catalog.fonts) do
        if face ~= selected then
            ok = eligible(face)
            if ok == nil then return nil end
            if ok then return face.path, face.id end
        end
    end
    return nil
end
ns.lookup, ns.readable, ns.pathKey = lookup, readable, pathKey
