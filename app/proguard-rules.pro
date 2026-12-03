# Nexora TV - reglas de R8
-keepattributes *Annotation*, InnerClasses, Signature, SourceFile, LineNumberTable

# Modelos de datos propios (parseo con kotlinx.serialization / reflejo en JsonElement)
-keep class com.nexoratv.app.data.** { *; }
-keep class com.nexoratv.app.ui.** { *; }

# kotlinx.serialization
-keepattributes RuntimeVisibleAnnotations, AnnotationDefault
-keepclassmembers class kotlinx.serialization.json.** { *** Companion; }
-keepclasseswithmembers class kotlinx.serialization.json.** { kotlinx.serialization.KSerializer serializer(...); }
-keep,includedescriptorclasses class com.nexoratv.app.**$$serializer { *; }

# OkHttp / Okio
-dontwarn okhttp3.**
-dontwarn okio.**
-dontwarn org.conscrypt.**
-dontwarn org.bouncycastle.**
-dontwarn org.openjsse.**

# Coil
-dontwarn coil.**
