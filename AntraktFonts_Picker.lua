-- Shared, on-demand comparison. Hosts retain their own selection and settings.
local _, ns = ...
local api, lookup, readable = AntraktFonts, ns.lookup, ns.readable
local words = {
    -- hint, search, all, recent, favorites, timer, mono, headings, captions, mixed,
    -- sans, serif, display, bold, apply, close, no matches, sample, failed, pin,
    -- missing sample characters, read-only mode
    enUS = {"Shift-click to search and compare fonts.","Search","All","Recent","Favorites","Timers","Mono","Headings","Captions","Mixed","Sans","Serif","Display","Bold","Apply","Close","No matching fonts","Haste","Unavailable","Set as A","This font lacks the sample characters.","Preview only"},
    deDE = {"Umschalt-Klick zum Suchen und Vergleichen von Schriften.","Suche","Alle","Zuletzt","Favoriten","Timer","Mono","Titel","Kleintext","Gemischt","Sans","Serif","Zierschrift","Fett","Anwenden","Schließen","Keine Treffer","Tempo","Nicht verfügbar","Als A","Zeichen für die Vorschau fehlen.","Nur Vorschau"},
    frFR = {"Maj-clic pour chercher et comparer les polices.","Rechercher","Toutes","Récentes","Favoris","Minuteurs","Mono","Titres","Légendes","Mixte","Sans","Sérif","Décoratif","Gras","Appliquer","Fermer","Aucune police trouvée","Hâte","Indisponible","Définir A","Caractères manquants pour cet exemple.","Aperçu uniquement"},
    esES = {"Mayús-clic para buscar y comparar fuentes.","Buscar","Todas","Recientes","Favoritas","Tiempos","Mono","Títulos","Rótulos","Mixto","Sans","Serif","Decorativa","Negrita","Aplicar","Cerrar","Sin resultados","Celeridad","No disponible","Fijar A","Faltan caracteres para esta muestra.","Solo vista previa"},
    itIT = {"Maiusc-clic per cercare e confrontare i caratteri.","Cerca","Tutti","Recenti","Preferiti","Timer","Mono","Titoli","Didascalie","Misto","Sans","Serif","Decorativo","Grassetto","Applica","Chiudi","Nessun risultato","Celerità","Non disponibile","Imposta A","Mancano alcuni caratteri del testo.","Solo anteprima"},
    ptBR = {"Shift-clique para pesquisar e comparar fontes.","Buscar","Todas","Recentes","Favoritas","Tempo","Mono","Títulos","Legendas","Misto","Sans","Serifa","Decorativa","Negrito","Aplicar","Fechar","Nenhuma fonte","Aceleração","Indisponível","Fixar A","Faltam caracteres para esta amostra.","Apenas prévia"},
    ruRU = {"Shift + щелчок — найти и сравнить шрифты.","Поиск","Все","Недавние","Избранное","Таймеры","Моно","Заголовки","Подписи","Языки","Гротеск","С засечками","Декор","Жирные","Применить","Закрыть","Нет подходящих шрифтов","Скорость","Недоступно","В образец A","В шрифте не хватает букв для примера.","Только просмотр"},
    koKR = {"Shift 클릭으로 글꼴 검색 및 비교","검색","전체","최근","즐겨찾기","타이머","고정폭","제목","설명","다국어","고딕","명조","장식","굵게","적용","닫기","일치하는 글꼴 없음","가속","사용 불가","A로 지정","이 글꼴에는 예시에 필요한 문자가 없습니다.","미리보기 전용"},
    zhCN = {"按住 Shift 点击以搜索和比较字体。","搜索","全部","最近","收藏","计时器","等宽","标题","说明","多语言","无衬线","衬线","装饰","粗体","应用","关闭","没有匹配的字体","急速","不可用","设为 A","此字体缺少示例文字中的字符。","仅预览"},
    zhTW = {"按住 Shift 點擊以搜尋和比較字型。","搜尋","全部","最近","收藏","計時器","等寬","標題","說明","多語言","無襯線","襯線","裝飾","粗體","套用","關閉","沒有符合的字型","加速","無法使用","設為 A","此字型缺少範例文字中的字元。","僅供預覽"},
    jaJP = {"Shift クリックでフォントを検索して比較します。","検索","すべて","履歴","お気に入り","タイマー","等幅","見出し","説明","多言語","ゴシック","明朝","装飾","太字","適用","閉じる","該当なし","速度","利用不可","A に設定","このフォントには見本の文字がありません。","プレビューのみ"},
}
words.esMX, words.enGB = words.esES, words.enUS
local function language(code)
    return readable(code) and type(code) == "string" and words[code] or words.enUS
end
function api.PickerHint(locale)
    return language(GetLocale and GetLocale() or locale)[1]
end

local roles = {"all","hud","timer","mono","heading","caption","mixed","sans","serif","display","bold","recent","favorite"}
local locales = {"enUS","deDE","frFR","esES","esMX","itIT","ptBR","ruRU","koKR","zhCN","zhTW","jaJP"}
local recent, panel, state = {}, nil, nil
local rowsPerPage = 9

local function inCombat()
    if not InCombatLockdown then return false end
    local ok, locked = pcall(InCombatLockdown)
    return not ok or not readable(locked) or locked ~= false
end
local function visible(owner)
    if not readable(owner) then return false end
    local ok, shown = pcall(function() return owner:IsVisible() end)
    return ok and readable(shown) and shown == true
end
local function positive(value)
    return readable(value) and type(value) == "number" and value > 0 and value < math.huge
end
local function panelScale(owner)
    local ui, parent = UIParent:GetEffectiveScale(), owner:GetEffectiveScale()
    local width, height = UIParent:GetWidth(), UIParent:GetHeight()
    if not positive(ui) or not positive(parent) or not positive(width) or not positive(height) then return nil end
    return ui / parent * math.min(1, (width-16)/680, (height-16)/496)
end
local function combine(outline, mono)
    if not mono then return outline end
    return outline == "" and "MONOCHROME" or outline .. ", MONOCHROME"
end
local function effects(flags)
    if not readable(flags) then return nil end
    if flags == nil or flags == "" then return "" end
    if type(flags) ~= "string" or #flags > 100 then return nil end
    local thin, thick, mono
    for field in (flags .. ","):gmatch("(.-),") do
        local token = field:match("^%s*([A-Z]+)%s*$")
        if token == "THICKOUTLINE" and not thick then thick = true
        elseif token == "OUTLINE" and not thin then thin = true
        elseif token == "MONOCHROME" and not mono then mono = true
        else return nil end
    end
    -- GetFont can report both outline bits for a thick outline.
    return combine(thick and "THICKOUTLINE" or thin and "OUTLINE" or "", mono)
end
local function tryFont(label, path, size, flags)
    label:SetFont(path, size, flags)
    local file, height, style = label:GetFont()
    return readable(file) and type(file) == "string" and ns.pathKey(file) == ns.pathKey(path)
        and readable(height) and type(height) == "number" and math.abs(height-size) <= 0.01
        and effects(style) == flags
end
local function paint(label, face, size, flags, text)
    local ok, applied = pcall(tryFont, label, face.path, size, flags)
    if ok and applied then label:SetText(text); return true end
    label:SetText("")
    return false
end

local function clipped(label)
    if not label or not label.IsTruncated then return false end
    local ok, result = pcall(label.IsTruncated, label)
    return ok and readable(result) and result == true
end
local function fitPair(a, b, ...)
    for i = 1, select("#", ...) do
        if not clipped(a) and not clipped(b) then return end
        local fallback = select(i, ...)
        if a then a:SetText(fallback) end
        if b then b:SetText(fallback) end
    end
end
local function compare(slot, face, tag, sample)
    local s, w = state, state.words
    slot.missing:Hide()
    slot.title:SetText(tag .. "    " .. (face and face.name or "-"))
    if not face then slot.preview:SetText(""); slot.digits:SetText(""); return false end
    local covered = api.SupportsText(face.id, sample)
    local loaded = paint(slot.preview, face, s.size, s.flags, covered and sample or "")
    local numbers = paint(slot.digits, face, s.size, s.flags, "0123456789")
    if not loaded or not numbers then
        slot.title:SetText(tag .. "    " .. w[19])
        slot.preview:SetText("")
        slot.digits:SetText("")
        return false
    end
    -- A can stay pinned across languages. Never present Latin text as that language's sample.
    if not covered then slot.missing:SetText(w[21]); slot.missing:Show() end
    return true, covered and slot.preview
end

local function render(retrying)
    local s = state
    if not s then return end
    local total = #s.list
    local pages = math.max(1, math.ceil(total/rowsPerPage))
    s.page = math.max(1, math.min(pages, s.page))
    panel.page:SetText(s.page .. " / " .. pages .. "    (" .. total .. ")")
    panel.empty:SetShown(total == 0)
    panel.prev:SetEnabled(s.page > 1)
    panel.next:SetEnabled(s.page < pages)
    for i, button in ipairs(panel.rows) do
        local face = s.list[(s.page-1)*rowsPerPage+i]
        if face then
            button.label:SetText((s.favorites[face.id] and "* " or "") .. face.name)
            button.selected:SetShown(s.b == face)
            button:Show()
        else button:Hide() end
    end
    panel.locale:SetText(s.locale)
    panel.size:SetText(tostring(s.size))
    panel.smaller:SetEnabled(s.size > 8)
    panel.larger:SetEnabled(s.size < 32)
    local mode = s.flags
    panel.outline:SetText(mode:find("THICK",1,true) and "A++" or mode:find("OUTLINE",1,true) and "A+" or "A")
    local word = language(s.locale)[18]
    local sample = word .. "  24.36%"
    local reference, a = compare(panel.a, s.a, "A", sample)
    local ready, b = compare(panel.b, s.b, "B", sample)
    fitPair(a, b, word .. " 24%", word, "Aa 24%")
    fitPair(reference and panel.a.digits, ready and panel.b.digits, "012345")
    s.ready = ready
    if s.b and s.rejected ~= s.b then s.rejected = nil end
    if s.b and s.rejected == s.b then panel.b.title:SetText(s.words[19]) end
    panel.apply:SetEnabled(s.ready and not s.rejected)
    panel.pin:SetEnabled(s.ready)
    -- A newly requested face can be temporarily unavailable. Never apply on a timer.
    s.retry = nil
    if not retrying and (s.a and not reference or s.b and not s.ready) and C_Timer and C_Timer.After then
        local token = {}
        s.retry = token
        C_Timer.After(0.15, function()
            if state == s and token == s.retry and not inCombat() then render(true) end
        end)
    end
end

local function searchText()
    local ok, query = pcall(panel.search.GetText, panel.search)
    if ok and readable(query) and type(query) == "string" then return query end
end
local function filter(sender)
    local s = state
    if not s then return end
    local role = roles[s.role]
    local special = role == "recent" or role == "favorite"
    local query = searchText()
    -- A delayed edit-box notification must not undo a click on a search result.
    if sender == panel.search and query == s.query then return end
    s.query = query
    panel.clear:SetShown(query ~= nil and query ~= "")
    local ids = query and api.FindFonts(s.locale, special and "all" or role, nil, query) or {}
    local list = {}
    local function add(id)
        if s.allowed[id] and (role ~= "favorite" or s.favorites[id]) then list[#list+1] = lookup(id) end
    end
    if role == "recent" then
        local visible = {}
        for _, id in ipairs(ids) do visible[id] = true end
        for _, id in ipairs(recent) do if visible[id] then add(id) end end
    else
        for _, id in ipairs(ids) do add(id) end
    end
    s.page, s.list, s.b = 1, list, list[1]
    for i, face in ipairs(list) do
        if s.preferred == face then s.b, s.page = face, math.ceil(i/rowsPerPage); break end
    end
    if not s.a then s.a = s.b end
    for i, button in ipairs(panel.roles) do button.selected:SetShown(i == s.role) end
    render()
end

local function currentResults(s)
    if searchText() == s.query then return true end
    -- The text changed before OnTextChanged arrived. Refresh and wait for a new click.
    filter()
    return false
end
local function close()
    state = nil
    panel:UnregisterEvent("PLAYER_REGEN_DISABLED")
    panel.search:ClearFocus()
    panel:Hide()
    panel:SetParent(UIParent)
end
local function remember(id)
    for i, current in ipairs(recent) do if current == id then table.remove(recent,i); break end end
    table.insert(recent,1,id)
    recent[9] = nil
    panel.roles[12]:Enable()
end
local function apply()
    local s = state
    if not s or not s.ready or s.rejected or not s.onSelect or s.committing then return end
    local face = s.b
    s.committing = true
    if not visible(s.owner) or inCombat() or state ~= s or s.b ~= face or not s.ready or not currentResults(s) then
        s.committing = false
        return
    end
    local ok, accepted = pcall(s.onSelect, face.path, face.id, face.name)
    s.committing = false
    if ok and readable(accepted) and accepted == true then
        remember(face.id)
        if state == s then close() end
    elseif state == s and s.b == face then
        s.rejected = face
        panel.b.title:SetText(s.words[19])
        panel.apply:SetEnabled(false)
    end
end

local function fill(parent, layer, r, g, b, alpha)
    local texture = parent:CreateTexture(nil, layer)
    texture:SetAllPoints()
    texture:SetColorTexture(r,g,b,alpha)
    return texture
end
local function place(widget, parent, x,y,w,h)
    widget:SetPoint("TOPLEFT",parent,"TOPLEFT",x,-y)
    widget:SetSize(w,h)
    return widget
end
local function label(parent,x,y,w,h,style,center)
    local l = place(parent:CreateFontString(nil,"OVERLAY",style or "GameFontHighlight"),parent,x,y,w,h)
    l:SetJustifyH(center and "CENTER" or "LEFT")
    l:SetWordWrap(false)
    l:SetTextColor(0.94,0.96,1)
    return l
end
local function button(parent,x,y,w,h,action,left)
    local btn = place(CreateFrame("Button",nil,parent),parent,x,y,w,h)
    fill(btn,"BACKGROUND",0.10,0.15,0.19,1)
    btn.selected = fill(btn,"BORDER",0.05,0.38,0.33,1)
    btn.selected:Hide()
    local highlight = fill(btn,"HIGHLIGHT",0.34,0.88,0.76,0.17)
    btn:SetHighlightTexture(highlight)
    local inset = left and 8 or 4
    btn.label = label(btn,inset,0,w-2*inset,h,"GameFontHighlight",not left)
    function btn:SetText(text) self.label:SetText(text) end
    btn:SetScript("OnDisable",function(self) self:SetAlpha(0.42) end)
    btn:SetScript("OnEnable",function(self) self:SetAlpha(1) end)
    btn:SetScript("OnClick",action)
    return btn
end
local function step(change)
    if state then state.page = state.page+change; render() end
end
local function resize(change)
    if state then state.size = math.min(32,math.max(8,state.size+change)); render() end
end
local function cycleLocale()
    if not state then return end
    local current = 1
    for i, code in ipairs(locales) do if code == state.locale then current = i end end
    for j = 1, #locales do
        local code = locales[(current+j-1)%#locales+1]
        for id in pairs(state.allowed) do
            if api.SupportsLocale(id,code) then state.locale=code; filter(); return end
        end
    end
end
local function card(y)
    local box = place(CreateFrame("Frame",nil,panel),panel,321,y,339,121)
    fill(box,"BACKGROUND",0.074,0.115,0.145,1)
    box.title = label(box,15,7,310,21,"GameFontNormal")
    box.title:SetTextColor(0.51,0.95,0.81)
    box.preview = label(box,10,31,319,41,nil,true)
    box.missing = label(box,10,31,319,41,nil,true)
    box.missing:SetWordWrap(true)
    box.missing:SetTextColor(1,0.82,0.48)
    box.digits = label(box,10,73,319,41,nil,true)
    return box
end
local function create()
    panel = CreateFrame("Frame","AntraktFontsComparison",UIParent)
    panel:Hide()
    panel:SetSize(680,496)
    panel:SetPoint("CENTER",UIParent,"CENTER")
    panel:SetFrameStrata("FULLSCREEN_DIALOG")
    panel:SetClampedToScreen(true)
    panel:EnableMouse(true)
    panel:EnableMouseWheel(true)
    panel:SetScript("OnMouseWheel",function(_, delta) if delta ~= 0 then step(delta > 0 and -1 or 1) end end)
    panel:SetScript("OnHide",function() if state then close() end end)
    panel:SetScript("OnEvent",close)
    if UISpecialFrames then table.insert(UISpecialFrames,"AntraktFontsComparison") end
    fill(panel,"BACKGROUND",0.025,0.049,0.071,0.99)
    local title = label(panel,20,13,242,30,"GameFontNormalLarge")
    title:SetText("Antrakt Fonts")
    title:SetTextColor(0.51,0.95,0.81)
    panel.searchLabel = label(panel,238,17,100,23)
    panel.search = place(CreateFrame("EditBox",nil,panel),panel,343,15,192,26)
    fill(panel.search,"BACKGROUND",0.10,0.15,0.19,1)
    panel.search:SetFontObject("GameFontHighlight")
    panel.search:SetTextColor(0.94,0.96,1)
    panel.search:SetTextInsets(7,7,0,0)
    panel.search:SetAutoFocus(false)
    panel.search:SetMaxLetters(64)
    panel.search:SetMaxBytes(128)
    panel.search:SetScript("OnTextChanged",filter)
    panel.search:SetScript("OnEscapePressed",close)
    panel.search:SetScript("OnEnterPressed",function(self) self:ClearFocus() end)
    panel.clear = button(panel,539,15,28,26,function() panel.search:SetText("") end)
    panel.clear:SetText("x")
    panel.locale = button(panel,583,15,77,26,cycleLocale)
    panel.roles, panel.rows = {}, {}
    for i = 1, #roles do
        local row = i > 7 and 1 or 0
        local width = row == 0 and 92 or 107
        local n = i-1-row*7
        panel.roles[i] = button(panel,20+n*width,58+row*32,width-4,28,function()
            if state then state.role=i; filter() end
        end)
    end
    for i = 1,rowsPerPage do
        panel.rows[i] = button(panel,20,135+(i-1)*34,284,31,function()
            local face = state and currentResults(state) and state.list[(state.page-1)*rowsPerPage+i]
            if face then state.b, state.preferred = face, face; render() end
        end,true)
    end
    panel.empty = label(panel,20,252,284,48,nil,true)
    panel.prev = button(panel,20,454,57,27,function() step(-1) end)
    panel.prev:SetText("<")
    panel.page = label(panel,80,454,163,27,nil,true)
    panel.next = button(panel,247,454,57,27,function() step(1) end)
    panel.next:SetText(">")
    panel.a, panel.b = card(135),card(264)
    panel.pin = button(panel,321,397,152,30,function()
        if state and state.ready and currentResults(state) then
            state.a = state.b
            remember(state.a.id)
            render()
        end
    end)
    panel.smaller = button(panel,523,397,40,30,function() resize(-1) end)
    panel.smaller:SetText("-")
    panel.size = label(panel,563,397,57,30,nil,true)
    panel.larger = button(panel,620,397,40,30,function() resize(1) end)
    panel.larger:SetText("+")
    panel.outline = button(panel,477,397,40,30,function()
        if not state then return end
        local style = state.flags
        local mono = style:find("MONOCHROME",1,true)
        local mode = style:find("THICK",1,true) and "" or style:find("OUTLINE",1,true) and "THICKOUTLINE" or "OUTLINE"
        state.flags = combine(mode, mono)
        render()
    end)
    panel.cancel = button(panel,321,448,152,33,close)
    panel.apply = button(panel,486,448,174,33,apply)
    panel.apply.selected:Show()
    panel.readOnly = label(panel,486,448,174,33,nil,true)
    panel.readOnly:SetTextColor(0.7,0.79,0.85)
end

local function allowedFonts(choices)
    local allowed, favorites = {}, {}
    if choices == nil then
        for _,id in ipairs(api.FindFonts()) do allowed[id]=true end
    elseif type(choices) == "table" and getmetatable(choices) == nil then
        for i = 1, 257 do
            local item = rawget(choices,i)
            if not readable(item) then return end
            if item == nil then break end
            local id, favorite
            if type(item) == "table" then
                id = api.GetFontID(rawget(item,"id")) or api.GetFontID(rawget(item,"path"))
                favorite = rawget(item,"favorite")
            else id = api.GetFontID(item) end
            if id then
                allowed[id] = true
                favorites[id] = favorites[id] or readable(favorite) and favorite == true
            end
        end
    end
    return allowed, favorites
end

function api.OpenPicker(options)
    if not readable(options) or type(options) ~= "table" or getmetatable(options) ~= nil or inCombat() then return false end
    local owner, locale, size, flags = options.owner, options.locale, options.size, options.flags
    if not readable(owner) or type(owner) ~= "table" or owner == panel or not visible(owner)
        or not readable(options.choices) or not readable(options.onSelect)
        or options.onSelect ~= nil and type(options.onSelect) ~= "function" then return false end
    -- Check the new owner's geometry before replacing an open comparison.
    local measured, scale = pcall(panelScale, owner)
    if not measured or not positive(scale) then return false end
    local allowed, favorites = allowedFonts(options.choices)
    if not allowed or not next(allowed) then return false end
    if not readable(size) or type(size) ~= "number" or size ~= size then size=14 end
    if not readable(locale) or type(locale) ~= "string" or not words[locale] then locale = GetLocale() end
    if locale == "enGB" or not words[locale] then locale="enUS" end
    flags = effects(flags) or ""
    if not panel then create() end
    if state then close() end
    -- GameFont labels follow the client. The host locale only filters faces and samples.
    local w = language(GetLocale())
    panel:SetParent(owner)
    panel:SetScale(scale)
    panel:SetFrameStrata("FULLSCREEN_DIALOG")
    panel.search:SetText("")
    panel.searchLabel:SetText(w[2])
    panel.cancel:SetText(w[16])
    panel.apply:SetText(w[15])
    panel.apply:SetShown(options.onSelect ~= nil)
    panel.readOnly:SetText(w[22])
    panel.readOnly:SetShown(options.onSelect == nil)
    panel.pin:SetText(w[20])
    panel.empty:SetText(w[17])
    local captions = {w[3],"HUD",w[6],w[7],w[8],w[9],w[10],w[11],w[12],w[13],w[14],w[4],w[5]}
    for i,btn in ipairs(panel.roles) do btn:SetText(captions[i]) end
    panel.roles[12]:SetEnabled(#recent > 0)
    panel.roles[13]:SetEnabled(false)
    for _, favorite in pairs(favorites) do if favorite then panel.roles[13]:Enable(); break end end
    local face = lookup(options.selected)
    if not face or not allowed[face.id] then face=nil end
    state = {owner=owner, words=w, locale=locale, allowed=allowed, favorites=favorites,
        preferred=options.onSelect and face or nil, a=face, role=1, onSelect=options.onSelect, flags=flags,
        size=math.max(8,math.min(32,math.floor(size+0.5)))}
    panel:RegisterEvent("PLAYER_REGEN_DISABLED")
    filter()
    panel:Show()
    return true
end

-- Read-only gallery. It never writes a global font or another addon's settings.
if SlashCmdList and not SlashCmdList.ANTRAKTFONTS and not SLASH_ANTRAKTFONTS1 then
    SLASH_ANTRAKTFONTS1 = "/antraktfonts"
    SlashCmdList.ANTRAKTFONTS = function()
        if state then close()
        else api.OpenPicker({owner=UIParent, locale=GetLocale(), selected="antrakt-ui-sans"}) end
    end
end
