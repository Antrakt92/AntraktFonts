local ns = {}
for _, name in ipairs({"Catalog", "Query"}) do
    assert(loadfile("AntraktFonts_" .. name .. ".lua"))("AntraktFonts", ns)
end
local api, count = AntraktFonts, 0
local function check(value)
    count = count+1
    assert(value)
end
local data = api.GetCatalog()
local all = api.FindFonts()
check(#all == 51 and all[51] == data.baseline.id)
check(#api.FindFonts("ruRU") == 40 and #api.FindFonts("ruRU","timer") == 26)
check(#api.FindFonts("enGB","timer") == 28 and #api.FindFonts("xxXX") == 0)
check(#api.FindFonts(nil, "unsupported") == 0)
check(#api.FindFonts("ruRU", false) == 0)
check(#api.FindFonts("enUS",nil,nil,"[") == 0)
check(api.FindFonts("ruRU","hud",nil,"CoNdEnSeD BoLD")[1] == "noto-sans-condensed-bold")
check(api.FindFonts("ruRU","caption",nil,"Caption")[1] == "pt-sans-caption")
check(#api.FindFonts("enUS",nil,"⚠") == 5)
check(api.GetFontID("Interface/AddOns/StatsPro/fonts/FiraMono-Regular.ttf") == "hack")
check(api.GetFontID("interface/addons/doyouneedit/fonts/antraktuisans.ttf") == data.baseline.id)
check(api.GetFontID("hack-regular.ttf") == nil and api.GetFontID("Hack") == nil)
check(api.GetFontID("Interface/AddOns/Other/fonts/Hack-Regular.ttf") == nil)
check(api.GetFontID("Interface/AddOns/StatsPro/fonts/OrelegaOne-Regular.ttf") == nil)
check(api.SupportsLocale("do-hyeon","enUS") and api.SupportsLocale("do-hyeon","ruRU") == false)
check(api.SupportsLocale("missing","ruRU") == nil and api.SupportsLocale("hack","xxYY") == nil)
check(api.SupportsLocale("source-han-sans-cn","zhTW") == false)
check(api.SupportsLocale("source-han-serif-tw","jaJP") == false)
check(api.SupportsText("source-han-serif-tw","繁體かなㇰ"))
check(api.SupportsText("source-han-sans-tw","内応") == false)
check(api.SupportsText("pt-sans","Ёж\n\t12.5%"))
local ok, code = api.SupportsText("antrakt-ui-sans","!⚠")
check(ok == false and code == 0x26A0)
check(api.SupportsText("hack","|Krt123|k") == nil)
check(api.SupportsText("hack","") and api.SupportsText("hack",string.rep("x",4097)) == nil)
for _, s in ipairs({"\128","\192\128","\193\191","\194","\224\159\128","\237\160\128",
        "\240\143\191\191","\244\144\128\128","\245\128\128\128","⚠\240"}) do
    check(api.SupportsText("hack",s) == nil)
end
local preferred = "pt-sans"
local _, id = api.ResolveFont(preferred,"한글")
check(id == data.baseline.id)
check(api.ResolveFont(preferred,"⚠") == data.fonts[1].path)
check(select(2,api.ResolveFont(preferred,"Ёж")) == preferred)
check(api.ResolveFont("missing","\244\143\191\191") == nil)
-- A forwarded lookup must supply one nil, even when no font covers the label.
check(select("#", api.ResolveFont("hack", "\244\143\191\191")) == 1)
check(type(api.ResolveFont("hack", "x", "xxYY")) == "nil")
check(api.ResolveFont("hack","\128") == nil and api.ResolveFont("hack","|Kname|k") == nil)
local hidden = setmetatable({}, {__index=function() error("read protected input") end})
canaccessvalue = function(value) return not rawequal(value,hidden) end
check(api.SupportsText("hack",hidden) == nil and api.GetFontID(hidden) == nil)
check(api.ResolveFont("hack",hidden) == nil and #api.FindFonts(hidden) == 0)
issecretvalue = function(value) return value == "secret" end
check(api.SupportsText("hack","secret") == nil and api.SupportsLocale("hack","secret") == nil)
for _, key in ipairs({"canaccessvalue", "issecretvalue"}) do
    local original = _G[key]
    _G[key] = function(value)
        if value == "unreadable" then error("restricted") end
        return original(value)
    end
    check(api.GetFontID("unreadable") == nil and api.SupportsText("hack","unreadable") == nil)
    check(api.SupportsLocale("hack","unreadable") == nil and #api.FindFonts(nil,nil,nil,"unreadable") == 0)
    check(api.ResolveFont("hack","unreadable") == nil)
    _G[key] = original
end
for _, row in ipairs(data.fonts) do
    check(api.GetFontID(row.path) == row.id)
    check(api.SupportsText(row.id,"0123456789") == true)
    for symbol, expected in pairs(row.punctuation) do
        local n = tonumber(symbol:sub(3),16)
        local text = n < 2048 and string.char(192+math.floor(n/64),128+n%64)
            or string.char(224+math.floor(n/4096),128+math.floor(n/64)%64,128+n%64)
        check(api.SupportsText(row.id,text) == expected)
    end
end
data.fonts[1].traits.digitWidth = 0
check(api.GetCatalog().fonts[1].traits.digitWidth == 636)
print("Coverage, IDs and roles: " .. count .. " checks passed")
