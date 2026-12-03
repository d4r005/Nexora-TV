' Utilidades de JSON y compatibilidad de nombres con las pantallas existentes.

function Q(s as String) as String
    return Chr(34) + JsonEsc(s) + Chr(34)
end function

function JsonEsc(s as String) as String
    bs = Chr(92)
    out = s.Replace(bs, bs + bs)
    out = out.Replace(Chr(34), bs + Chr(34))
    out = out.Replace(Chr(13), " ")
    out = out.Replace(Chr(10), " ")
    out = out.Replace(Chr(9), " ")
    return out
end function

function AsInt(v as Dynamic) as Integer
    if v = invalid then return 0
    if Type(v) = "String" or Type(v) = "roString" then return Int(Val(v))
    return Int(v)
end function

' Alias: la implementacion real vive en source/72ab4.brs
function Api_ParseOp(rawResp as String) as Dynamic
    return Api_Parse(rawResp)
end function
