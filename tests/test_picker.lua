local ns, widgets, checked = {}, {}, 0
local function check(value, message) checked=checked+1; assert(value, message) end
local function noop() end
local methods = {}
for key in ("SetPoint SetSize SetFrameStrata SetClampedToScreen EnableMouse EnableMouseWheel SetAllPoints SetColorTexture SetJustifyH SetWordWrap SetHighlightTexture SetAlpha SetTextColor SetAutoFocus SetMaxLetters SetMaxBytes ClearFocus SetTextInsets"):gmatch("%S+") do
    methods[key]=noop
end
local function widget(parent)
    local f = setmetatable({parent=parent,scripts={},shown=true}, {__index=methods})
    widgets[#widgets+1] = f
    return f
end
function methods:SetFontObject(font) self.fontObject=font end
function methods:GetEffectiveScale() return 1 end
function methods:SetScale(scale) self.scale=scale end
function methods:GetWidth() return 800 end
function methods:GetHeight() return 600 end
function methods:CreateTexture() return widget(self) end
function methods:CreateFontString() return widget(self) end
function methods:SetParent(p) self.parent=p end
function methods:IsVisible() return self.shown and (not self.parent or self.parent:IsVisible()) end
function methods:SetScript(event,handler) self.scripts[event]=handler end
function methods:RegisterEvent(event) self.event=event end
function methods:UnregisterEvent() self.event=nil end
function methods:Hide()
    if not self.shown then return end
    self.shown=false
    if self.scripts.OnHide then self.scripts.OnHide(self) end
end
function methods:Show() self.shown=true end
function methods:SetShown(v) self.shown=v end
function methods:SetEnabled(v) self.enabled=v end
function methods:Enable() self:SetEnabled(true) end
function methods:SetText(v) self.value=v; if self.scripts.OnTextChanged then self.scripts.OnTextChanged(self) end end
function methods:GetText() return self.value end
function methods:SetFont(file,size,flags)
    self.paints=(self.paints or 0)+1
    if not self.fail then self.file,self.size,self.flags=file,size,flags end
end
function methods:GetFont() return self.file,self.size,self.flags end
function methods:IsTruncated() return self.limit and #self.value > self.limit end
function methods:click() assert(self.enabled ~= false); self.scripts.OnClick(self) end
function CreateFrame(_,name,parent)
    local frame = widget(parent)
    if name then _G[name]=frame end
    return frame
end
function GetLocale() return "enUS" end
local combat=false
function InCombatLockdown() return combat end
UIParent, UISpecialFrames, SlashCmdList = widget(), {}, {}
local original = #widgets
for _,file in ipairs({"Catalog","Query","Picker"}) do
    assert(loadfile("AntraktFonts_"..file..".lua"))("AntraktFonts", ns)
end
local api = AntraktFonts
check(#widgets == original)
local owner, other, accepted = widget(UIParent), widget(UIParent), {}
local options = {owner=owner,locale="ruRU",flags="THICKOUTLINE, MONOCHROME",size=13,
    selected="Interface/AddOns/StatsPro/fonts/FiraMono-Regular.ttf",
    choices={{id="hack",favorite=true},"pt-sans",{path=ns.lookup("orelega-one").path},"unknown","hack"},
    onSelect=function(path,id,name)
        check(path == ns.lookup(id).path and name == ns.lookup(id).name)
        accepted[#accepted+1]=id
        return true
    end}
check(not api.OpenPicker({}) and not api.OpenPicker({owner=owner,choices={}}))
check(api.OpenPicker(options))
local view = AntraktFontsComparison
check(view.search.fontObject=="GameFontHighlight")
check(view.parent==owner and view:IsVisible() and view.event=="PLAYER_REGEN_DISABLED")
check(view.a.preview.file==ns.lookup("hack").path and view.b.preview.file==view.a.preview.file)
check(view.a.preview.size==13 and view.a.preview.flags==options.flags)
check(view.a.preview.value:find("Скорость") and not view.rows[4].shown)
view.roles[13]:click()
check(view.rows[1].label.value=="* Hack" and not view.rows[2].shown)
check(view.apply.label.value=="Apply" and view.rows[1].face==nil)
view.rows[1].face={id="invalid",path="fake"}
view.rows[1]:click()
check(view.b.preview.file==ns.lookup("hack").path)
view.rows[1].face=nil
view.roles[1]:click()
view.search:SetText("orelega")
check(view.rows[1].label.value=="Orelega One" and view.a.preview.file ~= view.b.preview.file)
view.pin:click()
check(view.a.preview.file==view.b.preview.file and #accepted==0)
view.search:SetText("[]")
check(view.empty.shown and not view.apply.enabled)
view.search:SetText("pt sans")
view.outline:click()
check(view.b.preview.flags=="MONOCHROME")
view.apply:click()
check(not view.shown and accepted[1]=="pt-sans" and not view.event and view.parent==UIParent)
local total=#widgets
check(api.OpenPicker(options))
view.roles[12]:click()
check(view.rows[1].label.value=="PT Sans")
view.scripts.OnEvent(view,"PLAYER_REGEN_DISABLED")
check(not view.shown and #accepted==1)
combat=true
check(not api.OpenPicker(options))
combat=false
check(api.OpenPicker(options))
view:Hide()
view.apply.scripts.OnClick()
check(#accepted==1 and view.parent==UIParent)
check(api.OpenPicker(options))
local retries = {}
C_Timer = {After=function(_,f) retries[#retries+1]=f end}
view.b.preview.fail=true
view.search:SetText("orelega")
check(not view.apply.enabled)
view.apply.scripts.OnClick()
check(#accepted==1)
view.b.preview.fail=false
check(#retries==1)
retries[1]()
check(view.apply.enabled and #retries==1)
view.b.preview.fail=true
view.search:SetText("pt sans")
check(#retries==2)
retries[2]()
check(not view.apply.enabled and #retries==2)
view.search:SetText("hack")
view.b.preview.fail=false
view.search.scripts.OnEscapePressed()
retries[3]()
check(not view.shown and #accepted==1)
check(not view.shown)
local attempts=0
options.onSelect=function() attempts=attempts+1; error("stale profile") end
check(api.OpenPicker(options))
view.a.preview.fail=true
view.a.preview.file="not-loaded"
view.search:SetText("orelega")
check(view.apply.enabled and #retries==4)
view.apply:click()
check(view.shown and not view.apply.enabled)
view.a.preview.fail=false
retries[4]()
view.outline:click()
view.apply.scripts.OnClick()
check(not view.apply.enabled and attempts==1)
view.search:SetText("hack")
check(view.apply.enabled)
owner:Hide()
view.scripts.OnHide(view)
check(not view.shown and not api.OpenPicker(options))
SlashCmdList.ANTRAKTFONTS()
check(view.shown and not view.apply.shown)
view.next:click()
view.rows[1]:click()
check(view.b.preview.file==api.GetCatalog().fonts[10].path)
view.search:SetText("Noto")
view.rows[2]:click()
check(view.b.preview.file==ns.lookup("noto-sans-condensed-bold").path)
-- The edit box may deliver another notification for the same text on a later frame.
view.search.scripts.OnTextChanged(view.search, true)
check(view.b.preview.file==ns.lookup("noto-sans-condensed-bold").path)
view.roles[11]:click()
check(view.rows[1].label.value=="Noto Sans Condensed Bold" and not view.rows[2].shown)
view.roles[1]:click()
check(view.rows[2].shown)
check(view.b.preview.file==ns.lookup("noto-sans-condensed-bold").path, "retain a clicked font across filters")
view.b.preview.limit,view.b.digits.limit=8,7
view.search:SetText("Press Start")
check(view.b.preview.value=="Haste" and view.b.digits.value=="012345", "keep the localized word when it fits")
check(view.a.preview.value==view.b.preview.value and view.a.digits.value==view.b.digits.value, "compare like for like")
view.b.preview.limit,view.b.digits.limit=nil,nil
view.locale:click()
check(view.locale.label.value=="deDE")
SlashCmdList.ANTRAKTFONTS()
check(not view.shown and #widgets==total and #UISpecialFrames==1 and #accepted==1)

owner:Show()
check(api.OpenPicker({owner=owner,locale="ruRU",selected="hack",size=32}))
view.a.preview.limit=#"Скорость"
view.search:SetText("Press Start")
check(view.a.preview.value=="Скорость" and view.b.preview.value=="Скорость")
view.a.preview.limit=8
view.outline:click()
check(view.a.preview.value=="Aa 24%" and view.b.preview.value=="Aa 24%")
view.a.preview.limit=nil
view:Hide()
local chosen
options.onSelect=function(_,id) chosen=id;return true end
check(api.OpenPicker(options))
view.rows[2]:click()
view.roles[1]:click()
check(view.b.preview.file==ns.lookup("pt-sans").path, "All cannot reset B to the saved font")
view.search:SetText("pt")
view.clear:click()
check(view.search.value=="" and not view.clear.shown and view.rows[3].shown)
view.apply:click()
check(chosen=="pt-sans" and not view.shown)

check(api.OpenPicker({owner=owner,locale="enUS",selected="hack",size=32}))
check(view.readOnly.shown and not view.apply.shown and not view.larger.enabled)
view.search:SetText("Noto")
view.rows[2]:click()
view.clear:click()
check(view.b.preview.file==ns.lookup("noto-sans-condensed-bold").path)
local selected
for _,row in ipairs(view.rows) do
    if row.shown and row.selected.shown then selected=row.label.value end
end
check(selected=="Noto Sans Condensed Bold", "clearing search returns to the selected page")
for i=1,8 do view.locale:click() end
check(view.locale.label.value=="koKR" and view.a.missing.shown and view.a.preview.value=="")
check(view.a.title.value:find("Hack") and view.b.preview.value:find("가속") and not view.b.missing.shown)
check(view.a.digits.value==view.b.digits.value)
view.pin:click()
check(not view.a.missing.shown and view.a.preview.value==view.b.preview.value)

-- A failed replacement must leave the current owner, selection and event hooks intact.
local denied = {}
canaccessvalue=function(value) return not rawequal(value,denied) end
local previous=view.a.preview.file
for _,value in ipairs({denied,0,-1,math.huge,0/0,"1"}) do
    other.GetEffectiveScale=function() return value end
    check(not api.OpenPicker({owner=other}))
end
other.GetEffectiveScale=methods.GetEffectiveScale
other.IsVisible=function() return denied end
check(not api.OpenPicker({owner=other}))
other.IsVisible=function() error("no access") end
check(not api.OpenPicker({owner=other}))
UIParent.GetWidth=function() return denied end
check(not api.OpenPicker({owner=owner}))
UIParent.GetWidth=nil
UIParent.GetHeight=function() return 10 end
check(not api.OpenPicker({owner=owner}))
UIParent.GetHeight=nil
canaccesstable=function(t) return t~=options.choices end
check(not api.OpenPicker(options))
canaccesstable=nil
check(view.shown and view.parent==owner and view.a.preview.file==previous and view.event=="PLAYER_REGEN_DISABLED")
other.IsVisible=nil
other.GetEffectiveScale=function() return 0.5 end
check(api.OpenPicker({owner=other,size=8,flags=",, ",onSelect=options.onSelect}))
check(not view.smaller.enabled and not view.readOnly.shown and view.scale==2 and view.a.preview.flags=="")
chosen=nil
other.IsVisible=function() return denied end
view.apply:click()
check(not chosen, "an unreadable owner cannot accept a selection")
canaccessvalue=nil
view:Hide()

-- A first edit notification can lag behind a click, as well as being repeated.
check(api.OpenPicker(options))
view.rows[2]:click()
view.search.value="zzz"
view.apply:click()
check(not chosen and view.shown and view.empty.shown)
view.search:SetText("")
view.rows[2]:click()
view.search.value="zzz"
view.pin:click()
check(view.a.preview.file==ns.lookup("hack").path and view.empty.shown)
view.search:SetText("")
view.search.GetText=function() error("unreadable text") end
view.apply:click()
check(not chosen and not view.apply.enabled and view.empty.shown)
view.search.GetText=nil
view.search:SetText("")

-- A legacy preference may resolve to Hack, but a stale Fira Mono file cannot
-- prove that the renderer actually loaded Hack.
view.b.preview.fail=true
view.b.preview.file=options.selected
view.rows[1]:click()
check(not view.apply.enabled)
view.b.preview.file=ns.lookup("hack").path:upper():gsub("\\","/")
view.rows[1]:click()
check(view.apply.enabled)
view.b.preview.flags="MONOCHROME, OUTLINE, THICKOUTLINE"
view.rows[1]:click()
check(view.apply.enabled)
view.b.preview.flags="THICKOUTLINE,,MONOCHROME"
view.rows[1]:click()
check(not view.apply.enabled)
view.b.preview.fail=false
view.rows[1]:click()

-- The host can close the comparison, replace its results or re-enter Apply.
owner.IsVisible=function() view:Hide(); return true end
view.apply:click()
check(not chosen and not view.shown)
owner.IsVisible=nil
local calls=0
options.onSelect=function() calls=calls+1;return true end
check(api.OpenPicker(options))
owner.IsVisible=function() view.search:SetText("zzz");return true end
view.apply:click()
check(calls==0 and view.empty.shown)
view.search:SetText("")
owner.IsVisible=function() owner.IsVisible=nil;view.apply:click();return true end
view.apply:click()
check(calls==1 and not view.shown)

-- Missing initial selection used to paint B twice and schedule two cold retries.
local paints, scheduled = view.b.preview.paints, #retries
view.b.preview.fail,view.b.preview.file=true,"unloaded"
check(api.OpenPicker({owner=owner}))
check(view.b.preview.paints==paints+1 and #retries==scheduled+1)
check(not view.apply.enabled and view.b.preview.value=="" and view.b.digits.value=="")
view.b.preview.fail=false
retries[#retries]()
check(view.b.preview.value==view.a.preview.value and view.b.digits.value==view.a.digits.value)
view:Hide()
check(#widgets==total and #UISpecialFrames==1)
print("Font comparison and selection: "..checked.." checks passed")
