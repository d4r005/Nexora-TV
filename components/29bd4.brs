' MainScene: arranque, alta del dispositivo y navegacion entre pantallas.

sub init()
    m.setupScreen = m.top.FindNode("setupScreen")
    m.homeScreen  = m.top.FindNode("homeScreen")
    m.debugScreen = m.top.FindNode("debugScreen")
    m.debugScreen.ObserveField("action", "OnDebugAction")
    m.top.ObserveField("showDebug", "OnShowDebug")
    m.settingsScreen = m.top.FindNode("settingsScreen")
    m.settingsScreen.ObserveField("action", "OnSettingsAction")
    m.top.ObserveField("showSettings", "OnShowSettings")
    m.top.ObserveField("sessionStale", "OnSessionStale")
    if Api_HasSession()
        ShowHome()
    else
        ShowSetup()
    end if
end sub

sub OnShowSettings(event as Object)
    if event.GetData() <> true then return
    m.top.showSettings = false
    m.homeScreen.halt = true
    m.settingsScreen.visible = true
    m.settingsScreen.SetFocus(true)
end sub

sub OnSettingsAction(event as Object)
    action = SafeStr(event.GetData())
    if action = "historyCleared"
        m.homeScreen.CallFunc("ClearHistoryMemory")
    else if action = "close"
        m.settingsScreen.visible = false
        m.homeScreen.visible = true
        m.homeScreen.SetFocus(true)
    end if
end sub

sub ShowSetup()
    m.homeScreen.visible  = false
    m.setupScreen.visible = true
    m.setupScreen.SetFocus(true)
    m.setupScreen.status = "Preparando tu equipo..."
    m.renewing = false
    m.retryDelay = 0
    LoginDevice()
end sub

sub ShowHome()
    m.setupScreen.visible = false
    m.homeScreen.visible = true
    m.homeScreen.SetFocus(true)
    m.homeScreen.start = true
end sub

sub OnShowDebug(event as Object)
    if event.GetData() <> true then return
    m.top.showDebug = false
    m.homeScreen.halt = true
    m.debugScreen.visible = true
    m.debugScreen.SetFocus(true)
end sub

sub OnDebugAction(event as Object)
    action = SafeStr(event.GetData())
    if action = "renew"
        CloseDebug()
        m.top.sessionStale = true
    else if action = "wipe"
        Api_WipeSession()
        CloseDebug()
        ShowSetup()
    else if action = "close"
        CloseDebug()
        ShowHome()
    end if
end sub

sub CloseDebug()
    m.debugScreen.visible = false
end sub

sub OnSessionStale(event as Object)
    if event.GetData() <> true then return
    m.top.sessionStale = false
    if m.renewing = true then return
    LoginDevice()
end sub

' ---------------------------------------------------------------
'  Alta del dispositivo contra la API propia (config.json → authPath)
'  La respuesta esperada es: { userId, userToken, portalCode? }
' ---------------------------------------------------------------
sub LoginDevice()
    m.renewing = true
    Api_DeviceId()
    t = Api_LoginTask()
    if t = invalid
        RenewFailed("config.json no encontrado o invalido")
        return
    end if
    if m.loginTask <> invalid then m.loginTask.control = "STOP"
    m.loginTask = t
    m.loginTask.ObserveField("rawResp", "OnLoginResp")
    m.loginTask.ObserveField("error",   "OnLoginError")
    m.loginTask.control = "RUN"
end sub

sub OnLoginResp(event as Object)
    data = Api_ParseOp(event.GetData())
    if data = invalid or not IsValidStr(SafeStr(data.userId))
        RenewFailed("respuesta de alta sin userId")
        return
    end if
    cfg = Api_Config()
    portalCode = ""
    if cfg <> invalid then portalCode = SafeStr(cfg.defaultPortal)
    if IsValidStr(SafeStr(data.portalCode)) then portalCode = SafeStr(data.portalCode)
    id = Api_DeviceId()
    Api_SaveSession({
        drmId:      id.drmId,
        reserve1:   id.reserve1,
        userId:     SafeStr(data.userId),
        userToken:  SafeStr(data.userToken),
        portalCode: portalCode
    })
    m.renewing = false
    if m.retryTimer <> invalid then m.retryTimer.control = "stop"
    ShowHome()
end sub

sub OnLoginError(event as Object)
    RenewFailed(SafeStr(event.GetData()))
end sub

sub RenewFailed(why as String)
    m.renewing = false
    if Api_HasSession() then return
    if m.retryDelay = invalid or m.retryDelay < 5
        m.retryDelay = 5
    else
        m.retryDelay = m.retryDelay * 2
        if m.retryDelay > 60 then m.retryDelay = 60
    end if
    m.setupScreen.status = "Sin conexion. Reintentando en " + m.retryDelay.ToStr() + " s..."
    if m.retryTimer = invalid
        m.retryTimer = CreateObject("roSGNode", "Timer")
        m.retryTimer.repeat = false
        m.retryTimer.ObserveField("fire", "OnRetryTick")
    end if
    m.retryTimer.control = "stop"
    m.retryTimer.duration = m.retryDelay
    m.retryTimer.control = "start"
end sub

sub OnRetryTick(event as Object)
    if Api_HasSession() then return
    m.setupScreen.status = "Preparando tu equipo..."
    LoginDevice()
end sub
