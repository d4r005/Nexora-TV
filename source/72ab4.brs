' ==========================================================================
'  Capa de datos: configuracion, sesion, identidad y llamadas a la API
'  Todo apunta a TU backend (config.json). Sin blob cifrado, sin llaves
'  de terceros y sin suplantar la identidad de otra aplicacion.
' ==========================================================================

' ---------- Configuracion ----------
function Api_Config() as Dynamic
    if m.appConfig <> invalid then return m.appConfig
    raw = ReadAsciiFile("pkg:/config.json")
    if not IsValidStr(raw) then return invalid
    cfg = ParseJSON(raw)
    if cfg = invalid or not IsValidStr(SafeStr(cfg.base)) then return invalid
    m.appConfig = cfg
    return cfg
end function

' Alias historicos que siguen usando las pantallas existentes.
function v4a21() as Dynamic
    return Api_Config()
end function

' ---------- Sesion (registro del dispositivo) ----------
function Api_SessionSection() as Object
    return CreateObject("roRegistrySection", "app_session")
end function

function Api_Session() as Object
    reg = Api_SessionSection()
    if not reg.Exists("session") then return {}
    s = ParseJSON(reg.Read("session"))
    if s = invalid or Type(s) <> "roAssociativeArray" then return {}
    return s
end function

function Api_HasSession() as Boolean
    return IsValidStr(SafeStr(Api_Session().userToken))
end function

sub Api_SaveSession(session as Object)
    reg = Api_SessionSection()
    reg.Write("session", FormatJson(session))
    reg.Flush()
end sub

sub Api_WipeSession()
    reg = Api_SessionSection()
    reg.Delete("session")
    reg.Delete("lastReauth")
    reg.Flush()
end sub

' Alias historicos.
function v4a25() as Object : return Api_Session() : end function
sub v4a23(session as Object) : Api_SaveSession(session) : end sub
sub v4a24() : Api_WipeSession() : end sub
function v4a26() as Boolean : return Api_HasSession() : end function

' ---------- Identidad del dispositivo ----------
function Api_DeviceId() as Object
    s = Api_Session()
    if IsValidStr(SafeStr(s.drmId)) and IsValidStr(SafeStr(s.reserve1))
        return { drmId: SafeStr(s.drmId), reserve1: SafeStr(s.reserve1) }
    end if
    di = CreateObject("roDeviceInfo")
    seed = ""
    if di <> invalid then seed = SafeStr(di.GetChannelClientId())
    if seed = "" then seed = di.GetRandomUUID()
    rid = LCase(di.GetRandomUUID().Replace("-", ""))
    id = { drmId: rid, reserve1: Left(v4a16(seed + "|" + rid), 32) }
    s.drmId = id.drmId
    s.reserve1 = id.reserve1
    Api_SaveSession(s)
    return id
end function
function v4a27() as Object : return Api_DeviceId() : end function

' Datos reales del equipo. Ya no se finge un Pixel 3 ni una MAC fija.
function Api_DeviceInfo() as Object
    di = CreateObject("roDeviceInfo")
    ai = CreateObject("roAppInfo")
    model = "Roku"
    osBuild = ""
    mac = ""
    if di <> invalid
        model = SafeStr(di.GetModelDisplayName())
        if model = "" then model = "Roku " + SafeStr(di.GetModel())
        os = di.GetOSVersion()
        if os <> invalid then osBuild = SafeStr(os.major) + "." + SafeStr(os.minor) + "." + SafeStr(os.revision) + "." + SafeStr(os.build)
        mac = SafeStr(di.GetChannelClientId())
    end if
    version = "1.0.0"
    if ai <> invalid then version = SafeStr(ai.GetValue("major_version")) + "." + SafeStr(ai.GetValue("minor_version")) + "." + SafeStr(ai.GetValue("build_version"))
    return {
        model: model,
        device: SafeStr(di.GetModel()),
        osBuild: osBuild,
        mac: mac,
        cpu: "arm64-v8a",
        sdk: 31,
        brand: "Roku",
        buildId: osBuild,
        deviceId: mac,
        appVersion: version
    }
end function
function v4a34() as Object : return Api_DeviceInfo() : end function

' ---------- Valores que rellenan las plantillas de config.json ----------
function Api_Values(args as Object) as Object
    s = Api_Session()
    d = Api_DeviceInfo()
    cfg = Api_Config()
    vals = {
        sn:            JsonEsc(SafeStr(s.sn)),
        snToken:       JsonEsc(SafeStr(s.snToken)),
        userId:        JsonEsc(SafeStr(s.userId)),
        userToken:     JsonEsc(SafeStr(s.userToken)),
        portalCode:    JsonEsc(SafeStr(s.portalCode)),
        drmId:         JsonEsc(SafeStr(s.drmId)),
        reserve1:      JsonEsc(SafeStr(s.reserve1)),
        deviceId:      JsonEsc(SafeStr(d.deviceId)),
        appId:         JsonEsc(SafeStr(cfg.appId)),
        appVersion:    JsonEsc(SafeStr(cfg.appVersion)),
        model:         JsonEsc(d.model),
        device:        JsonEsc(d.device),
        osBuild:       JsonEsc(d.osBuild),
        buildId:       JsonEsc(d.buildId),
        brand:         JsonEsc(d.brand),
        mac:           JsonEsc(d.mac),
        cpu:           JsonEsc(d.cpu),
        sdk:           AsInt(d.sdk).ToStr()
    }
    if args = invalid then return vals
    for each k in args
        if args[k] <> invalid then vals[k] = JsonEsc(SafeStr(args[k]))
    end for
    return vals
end function

function Api_Render(tpl as String, vals as Object) as String
    out = tpl
    for each k in vals
        out = out.Replace("{{" + k + "}}", vals[k])
    end for
    return out
end function

' ---------- Construccion de peticiones ----------
' Alias historico usado por el reproductor.
function v4a28(tpl as String, vals as Object) as String
    return Api_Render(tpl, vals)
end function

function Api_OpBody(op as String, args as Object) as String
    cfg = Api_Config()
    if cfg = invalid then return ""
    entry = cfg.ops[op]
    if entry = invalid then return ""
    return Api_Render(entry.tpl, Api_Values(args))
end function

function Api_OpUrl(op as String) as String
    cfg = Api_Config()
    if cfg = invalid then return ""
    entry = cfg.ops[op]
    if entry = invalid then return ""
    return SafeStr(cfg.base) + SafeStr(entry.path)
end function

function Api_OpTask(op as String, args as Object) as Dynamic
    cfg = Api_Config()
    if cfg = invalid then return invalid
    body = Api_OpBody(op, args)
    if body = "" then return invalid
    t = CreateObject("roSGNode", "ApiTask")
    t.url     = Api_OpUrl(op)
    t.headers = cfg.headers
    t.body    = body
    return t
end function

' ---------- Alta del dispositivo en TU backend ----------
function Api_LoginTask() as Dynamic
    cfg = Api_Config()
    if cfg = invalid then return invalid
    d = Api_DeviceInfo()
    body = FormatJson({
        deviceId:   d.deviceId,
        appId:      SafeStr(cfg.appId),
        appVersion: SafeStr(cfg.appVersion),
        model:      d.model,
        os:         d.osBuild
    })
    t = CreateObject("roSGNode", "ApiTask")
    t.url     = SafeStr(cfg.base) + SafeStr(cfg.authPath)
    t.headers = cfg.headers
    t.body    = body
    return t
end function

' ---------- Respuestas ----------
function Api_Parse(rawResp as String) as Dynamic
    outer = ParseJSON(rawResp)
    if outer = invalid then return invalid
    rc = SafeStr(outer.returnCode)
    if rc = "" then rc = SafeStr(outer.code)
    if rc <> "" and rc <> "0" and rc <> "200"
        if Api_NeedsReauth(rc)
            sc = m.top.getScene()
            if sc <> invalid then sc.sessionStale = true
        end if
        return invalid
    end if
    data = outer.data
    if Type(data) = "String" and data <> ""
        return ParseJSON(data)
    end if
    return data
end function

function Api_NeedsReauth(code as String) as Boolean
    cfg = Api_Config()
    if cfg = invalid or cfg.reauthCodes = invalid then return false
    for each c in cfg.reauthCodes
        if SafeStr(c) = code then return true
    end for
    return false
end function
function v4a37(rc as String) as Boolean : return Api_NeedsReauth(rc) : end function

function Api_LicenseGone(err as Dynamic) as Boolean
    cfg = Api_Config()
    if cfg = invalid or cfg.licenseGoneCodes = invalid then return false
    e = LCase(SafeStr(err))
    for each c in cfg.licenseGoneCodes
        if Instr(1, e, LCase(SafeStr(c))) > 0 then return true
    end for
    return false
end function
