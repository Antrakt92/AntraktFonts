-- Exercise the actual bundled libraries and provider, not a fake media registry.
local checks = 0
local function check(value, message)
    checks = checks + 1
    assert(value, message)
end

local function band(left, right)
    local result, place = 0, 1
    while left > 0 and right > 0 do
        if left % 2 == 1 and right % 2 == 1 then result = result + place end
        left, right, place = math.floor(left / 2), math.floor(right / 2), place * 2
    end
    return result
end

local function load(env, path)
    local chunk = assert(loadfile(path))
    setfenv(chunk, env)
    return chunk("AntraktFonts", env.providerNamespace)
end

local function client(locale, missing, occupied, expectedCount)
    local env = setmetatable({ providerNamespace = {} }, { __index = _G })
    env._G = env
    env.getfenv = function() return env end
    env.strmatch = string.match
    env.GetLocale = function() return locale end
    env.bit = { band = band }
    env.securecallfunction = function(callback, ...) return callback(...) end
    env.C_UIFileAsset = { IsKnownFile = function() return not missing end }
    load(env, "libs/LibStub/LibStub.lua")
    load(env, "libs/CallbackHandler-1.0/CallbackHandler-1.0.lua")
    load(env, "libs/LibSharedMedia-3.0/LibSharedMedia-3.0.lua")
    load(env, "AntraktFonts_Catalog.lua")
    local media = env.LibStub("LibSharedMedia-3.0")
    local catalog = env.AntraktFonts.GetCatalog()
    check(catalog.baseline.id == "antrakt-ui-sans" and catalog.baseline.cyrillic and catalog.baseline.hans
        and catalog.baseline.hant and catalog.baseline.hangul, "baseline is exported with its original ID and coverage")
    check(catalog.baseline.path == "Interface\\AddOns\\AntraktFonts\\fonts\\AntraktUISans.ttf", "baseline uses the packaged provider path")
    if occupied then
        local all = media.LOCALE_BIT_western + media.LOCALE_BIT_ruRU
            + media.LOCALE_BIT_zhCN + media.LOCALE_BIT_zhTW + media.LOCALE_BIT_koKR
        for _, font in ipairs(catalog.fonts) do
            media:Register("font", font.name, "Interface\\AddOns\\OtherFonts\\" .. font.file, all)
        end
    end
    local registrations = 0
    local listener = {}
    media.RegisterCallback(listener, "LibSharedMedia_Registered", function(_, kind)
        if kind == "font" then registrations = registrations + 1 end
    end)
    local previousDefault, previousGlobal = media:GetDefault("font"), media:GetGlobal("font")
    local getter, copies = env.AntraktFonts.GetCatalog, 0
    env.AntraktFonts.GetCatalog = function()
        copies = copies + 1
        return getter()
    end
    load(env, "AntraktFonts_Query.lua")
    load(env, "AntraktFonts_Picker.lua")
    load(env, "AntraktFonts.lua")
    check(copies == 0, "provider startup requested " .. copies .. " public catalog copies")
    env.AntraktFonts.GetCatalog = getter
    local detached = getter()
    detached.fonts[1].id = "external-edit"
    check(env.AntraktFonts.GetFontID(catalog.fonts[1].path) == catalog.fonts[1].id)
    check(env.AntraktFonts.FindFonts()[1] == catalog.fonts[1].id)
    local fields = { enUS = "latin", ruRU = "cyrillic", zhCN = "hans", zhTW = "hant", koKR = "hangul" }
    local paths = media:HashTable("font")
    for _, font in ipairs(catalog.fonts) do
        local expected
        if occupied then expected = "Interface\\AddOns\\OtherFonts\\" .. font.file
        elseif not missing and (font[fields[locale] or "latin"]
            or (font.latinLocales and font.latinLocales[locale])) then expected = font.path end
        check(paths[font.name] == expected, "actual LSM locale/existence/ownership: " .. locale .. "/" .. font.name)
    end
    check(media:GetDefault("font") == previousDefault, "provider does not change the media default")
    check(media:GetGlobal("font") == previousGlobal, "provider does not change global overrides")
    check(registrations == (not missing and not occupied and expectedCount or 0),
        "expected number of new registrations for " .. locale)
    if not occupied and not missing and locale == "zhTW" then
        for _, name in ipairs({ "Source Han Sans CN", "Source Han Sans TW", "Source Han Serif CN", "Source Han Serif TW" }) do
            check(paths[name] ~= nil, "standard LSM keeps both regional forms on zhTW: " .. name)
        end
    end
    check(#env.AntraktFonts.GetCatalog().fonts == 50, "metadata remains available without new registrations")
end

-- Both archive flavors ship this same runtime. Package tests check each TOC.
local locales = {
    { "enUS", 50 }, { "deDE", 45 }, { "esES", 45 }, { "esMX", 45 }, { "frFR", 45 },
    { "itIT", 44 }, { "ptBR", 44 }, { "ruRU", 39 }, { "zhCN", 4 }, { "zhTW", 4 }, { "koKR", 2 },
}
for _, locale in ipairs(locales) do
    client(locale[1], false, false, locale[2])
    client(locale[1], false, true, locale[2])
    client(locale[1], true, false, locale[2])
end

local withoutLibrary = setmetatable({ providerNamespace = {} }, { __index = _G })
withoutLibrary._G = withoutLibrary
load(withoutLibrary, "AntraktFonts_Catalog.lua")
load(withoutLibrary, "AntraktFonts_Query.lua")
load(withoutLibrary, "AntraktFonts_Picker.lua")
load(withoutLibrary, "AntraktFonts.lua")
check(withoutLibrary.AntraktFonts.SupportsText("hack", "123"), "queries work without a media library")
check(#withoutLibrary.AntraktFonts.GetCatalog().fonts == 50, "metadata API does not depend on media registration")
print("Actual shared-media provider: " .. checks .. " checks passed")
