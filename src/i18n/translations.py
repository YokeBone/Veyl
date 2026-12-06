# 10 Most Popular Languages — Live instant switching without restarting the app

LANGUAGES: list[tuple[str, str]] = [
    ("tr", "Türkçe"),
    ("en", "English"),
    ("zh", "中文 (简体)"),
    ("es", "Español"),
    ("hi", "हिन्दी"),
    ("ar", "العربية"),
    ("pt", "Português"),
    ("ru", "Русский"),
    ("de", "Deutsch"),
    ("fr", "Français"),
]

TRANSLATIONS: dict[str, dict[str, str]] = {
    "tr": {
        "app_title": "Veyl",
        "tab_apps": "Uygulamalar",
        "tab_settings": "Ayarlar",
        "tab_logs": "Bağlantı Günlüğü",
        "proxy_status_on": "Aktif • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Motor Kapalı",
        "whole_pc_title": "Tüm PC Trafiği Modu",
        "whole_pc_desc": "Aktif edildiğinde tüm Windows uygulamaları (Chrome, Edge vb.) yerel şifreli motor üzerinden geçer. Kapatıldığında sistem anında eski haline döner.",
        "whole_pc_state_on": "AÇIK",
        "whole_pc_state_off": "KAPALI",
        "apps_header": "Kayıtlı Uygulamalar",
        "btn_add_app": "+ Uygulama Ekle (.exe)",
        "btn_launch": "Başlat",
        "btn_stop": "Durdur",
        "btn_shortcut": "Kısayol",
        "btn_remove": "Sil",
        "status_running": "Çalışıyor",
        "status_idle": "Hazır",
        "empty_apps": "Henüz uygulama eklenmedi.\n'+ Uygulama Ekle (.exe)' ile herhangi bir program seçebilirsin.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Firefox Profili",
        "adapter_generic_env": "Genel Proxy",
        "settings_general": "Genel Ayarlar",
        "chk_autostart": "Windows başladığında otomatik açılsın",
        "settings_lang": "Dil Seçimi (Anında Uygulanır)",
        "btn_reset_all": "Tüm Ayarları Kaldır ve Sıfırla",
        "reset_confirm_title": "Tüm Ayarları Sıfırla",
        "reset_confirm_msg": "Windows proxy ayarı kapatılacak, başlangıç kaydı silinecek, Discord güncelleyici ayarı temizlenecek ve tüm kayıtlı profiller sıfırlanacak.\n\nDevam etmek istiyor musun?",
        "reset_done_title": "Sıfırlama Tamamlandı",
        "reset_done_msg": "Yapılan tüm ayarlamalar tamamen kaldırıldı. Bilgisayarın varsayılan ağ durumuna döndü.",
        "shortcut_created_title": "Kısayol Oluşturuldu",
        "shortcut_created_msg": "Masaüstüne kısayol eklendi:\n{path}",
        "already_running_title": "Uygulama Zaten Açık",
        "already_running_msg": "{name} şu an açık. Kapatılıp Veyl ile yeniden başlatılsın mı?",
        "file_missing_title": "Dosya Bulunamadı",
        "file_missing_msg": "Seçili dosya artık mevcut değil:\n{path}",
        "pick_exe_title": "Başlatılacak .exe Dosyasını Seç",
        "btn_clear_log": "Günlüğü Temizle",
        "log_ready": "Hazır. Yerel motor başlatıldı (port {port}, strateji: {strategy}).",
        "log_launched": "Başlatıldı: {name} ({adapter})",
        "log_stopped": "Durduruldu: {name}",
        "log_whole_pc_on": "Tüm PC modu AÇILDI (127.0.0.1:{port}).",
        "log_whole_pc_off": "Tüm PC modu KAPATILDI (normal internet).",
        "log_reset": "Tüm ayarlar sıfırlandı ve Windows varsayılanlarına döndü.",
        "help_title": "Veyl Nasıl Kullanılır?",
        "help_body": (
            "1. Tek Uygulama Modu\n"
            "'+ Uygulama Ekle (.exe)' butonuna basıp istediğin programı seç (ör. Discord, Chrome, Firefox).\n"
            "Karttaki 'Başlat' ile açabilir, 'Durdur' ile kapatabilir veya 'Kısayol' ile masaüstüne tek tık kısayol koyabilirsin.\n\n"
            "2. Tüm PC Modu\n"
            "Tüm bilgisayarındaki uygulamaların bu sistemden geçmesini istersen üstteki yuvarlak düğmeyi sağa kaydırıp yeşil yap. "
            "Kapattığında veya Veyl'den çıktığında internetin anında normale döner.\n\n"
            "3. Ayarlar ve Dil\n"
            "Ayarlar sekmesinden Windows başlangıcında otomatik açılmayı açabilir, 10 dilden birini uygulamayı kapatmadan anında seçebilirsin.\n\n"
            "4. Acil Sıfırlama (Kırmızı Buton)\n"
            "Sol alttaki kırmızı buton, Veyl'in yaptığı tüm ayarlamaları tek tıkla geri alır ve temizler."
        ),
        "help_close": "Anladım",
        "update_available": "Yeni sürüm mevcut: {version}",
        "btn_download_update": "İndir",
    },
    "en": {
        "app_title": "Veyl",
        "tab_apps": "Applications",
        "tab_settings": "Settings",
        "tab_logs": "Connection Log",
        "proxy_status_on": "Active • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Engine Stopped",
        "whole_pc_title": "Whole-PC Traffic Mode",
        "whole_pc_desc": "When enabled, all Windows apps (Chrome, Edge, etc.) route through the local encrypted engine. Turning it off immediately restores normal networking.",
        "whole_pc_state_on": "ON",
        "whole_pc_state_off": "OFF",
        "apps_header": "Saved Applications",
        "btn_add_app": "+ Add App (.exe)",
        "btn_launch": "Start",
        "btn_stop": "Stop",
        "btn_shortcut": "Shortcut",
        "btn_remove": "Remove",
        "status_running": "Running",
        "status_idle": "Ready",
        "empty_apps": "No apps added yet.\nClick '+ Add App (.exe)' to choose any program.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Firefox Profile",
        "adapter_generic_env": "Generic Proxy",
        "settings_general": "General Settings",
        "chk_autostart": "Start automatically with Windows",
        "settings_lang": "Language (Applies Instantly)",
        "btn_reset_all": "Remove All Settings & Reset",
        "reset_confirm_title": "Reset All Settings",
        "reset_confirm_msg": "This will disable Windows proxy, remove auto-start, clean Discord updater config, and reset all saved profiles.\n\nDo you want to continue?",
        "reset_done_title": "Reset Complete",
        "reset_done_msg": "All changes have been completely removed. Your PC is back to default network settings.",
        "shortcut_created_title": "Shortcut Created",
        "shortcut_created_msg": "Desktop shortcut created:\n{path}",
        "already_running_title": "App Already Running",
        "already_running_msg": "{name} is currently running. Close and relaunch with Veyl?",
        "file_missing_title": "File Not Found",
        "file_missing_msg": "The selected file no longer exists:\n{path}",
        "pick_exe_title": "Select .exe Application",
        "btn_clear_log": "Clear Log",
        "log_ready": "Ready. Local engine started (port {port}, strategy: {strategy}).",
        "log_launched": "Started: {name} ({adapter})",
        "log_stopped": "Stopped: {name}",
        "log_whole_pc_on": "Whole-PC mode ENABLED (127.0.0.1:{port}).",
        "log_whole_pc_off": "Whole-PC mode DISABLED (direct internet).",
        "log_reset": "All settings removed and restored to Windows defaults.",
        "help_title": "How to Use Veyl?",
        "help_body": (
            "1. Per-App Mode\n"
            "Click '+ Add App (.exe)' and pick any program (e.g., Discord, Chrome, Firefox).\n"
            "Use 'Start' to launch, 'Stop' to close it, or 'Shortcut' to put a 1-click shortcut on your Desktop.\n\n"
            "2. Whole-PC Mode\n"
            "Slide the top toggle switch to the right (green) to route all Windows apps through Veyl. "
            "Turning it off or closing Veyl immediately restores normal internet.\n\n"
            "3. Settings & Language\n"
            "Enable Start with Windows or switch between 10 languages instantly without restarting.\n\n"
            "4. Emergency Reset (Red Button)\n"
            "The red button at the bottom-left removes every change made by Veyl in one click."
        ),
        "help_close": "Got it",
        "update_available": "New version available: {version}",
        "btn_download_update": "Download",
    },
    "zh": {
        "app_title": "Veyl",
        "tab_apps": "应用程序",
        "tab_settings": "设置",
        "tab_logs": "连接日志",
        "proxy_status_on": "运行中 • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "已停止",
        "whole_pc_title": "全机流量模式",
        "whole_pc_desc": "开启后，所有 Windows 应用将通过本地加密引擎连接。关闭后立即恢复默认网络。",
        "whole_pc_state_on": "开启",
        "whole_pc_state_off": "关闭",
        "apps_header": "已保存的应用",
        "btn_add_app": "+ 添加应用 (.exe)",
        "btn_launch": "启动",
        "btn_stop": "停止",
        "btn_shortcut": "快捷方式",
        "btn_remove": "删除",
        "status_running": "运行中",
        "status_idle": "就绪",
        "empty_apps": "尚未添加应用。\n点击“+ 添加应用 (.exe)”选择任意程序。",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Firefox 配置",
        "adapter_generic_env": "通用代理",
        "settings_general": "常规设置",
        "chk_autostart": "随 Windows 自动启动",
        "settings_lang": "语言选择（即时生效）",
        "btn_reset_all": "移除所有设置并重置",
        "reset_confirm_title": "重置所有设置",
        "reset_confirm_msg": "这将关闭 Windows 代理、删除开机自启、清理 Discord 配置并重置所有应用列表。\n\n是否继续？",
        "reset_done_title": "重置完成",
        "reset_done_msg": "所有更改已彻底移除，网络已恢复默认状态。",
        "shortcut_created_title": "快捷方式已创建",
        "shortcut_created_msg": "已创建桌面快捷方式：\n{path}",
        "already_running_title": "应用正在运行",
        "already_running_msg": "{name} 正在运行。是否关闭并通过 Veyl 重新启动？",
        "file_missing_title": "找不到文件",
        "file_missing_msg": "所选文件不存在：\n{path}",
        "pick_exe_title": "选择 .exe 文件",
        "btn_clear_log": "清空日志",
        "log_ready": "就绪。本地引擎已启动（端口 {port}，策略：{strategy}）。",
        "log_launched": "已启动：{name} ({adapter})",
        "log_stopped": "已停止：{name}",
        "log_whole_pc_on": "全机模式已开启 (127.0.0.1:{port})。",
        "log_whole_pc_off": "全机模式已关闭（直连网络）。",
        "log_reset": "所有设置已重置并恢复默认网络状态。",
        "help_title": "如何使用 Veyl？",
        "help_body": (
            "1. 单应用模式\n"
            "点击“+ 添加应用 (.exe)”选择任意程序（如 Discord、Chrome、Firefox）。\n"
            "点击“启动”运行、“停止”关闭，或点击“快捷方式”在桌面创建一键启动图标。\n\n"
            "2. 全机模式\n"
            "将顶部圆形开关向右滑动变为绿色，即可让整机流量通过 Veyl。关闭或退出时网络立即恢复正常。\n\n"
            "3. 设置与语言\n"
            "可在设置中开启开机自启，并即时切换 10 种语言，无需重启。\n\n"
            "4. 一键重置（红色按钮）\n"
            "左下角红色按钮可一键清除 Veyl 所做的全部更改。"
        ),
        "help_close": "明白了",
        "update_available": "发现新版本：{version}",
        "btn_download_update": "下载",
    },
    "es": {
        "app_title": "Veyl",
        "tab_apps": "Aplicaciones",
        "tab_settings": "Ajustes",
        "tab_logs": "Registro",
        "proxy_status_on": "Activo • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Detenido",
        "whole_pc_title": "Modo de tráfico de todo el PC",
        "whole_pc_desc": "Cuando está activo, todas las apps de Windows usan el motor cifrado local. Al desactivarlo, la red vuelve a la normalidad al instante.",
        "whole_pc_state_on": "ACTIVADO",
        "whole_pc_state_off": "DESACTIVADO",
        "apps_header": "Aplicaciones guardadas",
        "btn_add_app": "+ Añadir app (.exe)",
        "btn_launch": "Iniciar",
        "btn_stop": "Detener",
        "btn_shortcut": "Acceso directo",
        "btn_remove": "Eliminar",
        "status_running": "En ejecución",
        "status_idle": "Listo",
        "empty_apps": "Aún no hay apps.\nHaz clic en '+ Añadir app (.exe)' para elegir cualquier programa.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Perfil de Firefox",
        "adapter_generic_env": "Proxy genérico",
        "settings_general": "Ajustes generales",
        "chk_autostart": "Iniciar automáticamente con Windows",
        "settings_lang": "Idioma (Cambio instantáneo)",
        "btn_reset_all": "Eliminar todos los ajustes y restablecer",
        "reset_confirm_title": "Restablecer ajustes",
        "reset_confirm_msg": "Se desactivará el proxy de Windows, se eliminará el inicio automático, se limpiará Discord y se borrarán los perfiles.\n\n¿Deseas continuar?",
        "reset_done_title": "Restablecimiento completo",
        "reset_done_msg": "Se eliminaron todos los cambios. Tu PC volvió a la red predeterminada.",
        "shortcut_created_title": "Acceso directo creado",
        "shortcut_created_msg": "Acceso directo creado en el escritorio:\n{path}",
        "already_running_title": "Aplicación en ejecución",
        "already_running_msg": "{name} ya está abierto. ¿Cerrar y reiniciar con Veyl?",
        "file_missing_title": "Archivo no encontrado",
        "file_missing_msg": "El archivo seleccionado ya no existe:\n{path}",
        "pick_exe_title": "Seleccionar archivo .exe",
        "btn_clear_log": "Limpiar registro",
        "log_ready": "Listo. Motor local iniciado (puerto {port}, estrategia: {strategy}).",
        "log_launched": "Iniciado: {name} ({adapter})",
        "log_stopped": "Detenido: {name}",
        "log_whole_pc_on": "Modo Todo el PC ACTIVADO (127.0.0.1:{port}).",
        "log_whole_pc_off": "Modo Todo el PC DESACTIVADO (internet directo).",
        "log_reset": "Todos los ajustes fueron eliminados y restaurados.",
        "help_title": "¿Cómo usar Veyl?",
        "help_body": (
            "1. Modo por aplicación\n"
            "Pulsa '+ Añadir app (.exe)' y elige cualquier programa (Discord, Chrome, Firefox, etc.).\n"
            "Usa 'Iniciar' para abrirlo, 'Detener' para cerrarlo o 'Acceso directo' para crear un icono en el escritorio.\n\n"
            "2. Modo Todo el PC\n"
            "Desliza el interruptor superior hacia la derecha (verde) para aplicar Veyl a todo el equipo. "
            "Al apagarlo o cerrar Veyl, tu conexión vuelve al instante a la normalidad.\n\n"
            "3. Ajustes e idioma\n"
            "Activa el inicio con Windows o cambia entre 10 idiomas al instante sin reiniciar.\n\n"
            "4. Restablecimiento (Botón rojo)\n"
            "El botón rojo inferior izquierdo elimina todos los cambios hechos por Veyl con un clic."
        ),
        "help_close": "Entendido",
        "update_available": "Nueva versión disponible: {version}",
        "btn_download_update": "Descargar",
    },
    "hi": {
        "app_title": "Veyl",
        "tab_apps": "ऐप्स",
        "tab_settings": "सेटिंग्स",
        "tab_logs": "कनेक्शन लॉग",
        "proxy_status_on": "सक्रिय • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "बंद",
        "whole_pc_title": "पूरे PC का ट्रैफ़िक मोड",
        "whole_pc_desc": "चालू करने पर सभी Windows ऐप्स लोकल एन्क्रिप्टेड इंजन से चलेंगे। बंद करते ही सामान्य इंटरनेट तुरंत बहाल हो जाता है।",
        "whole_pc_state_on": "चालू",
        "whole_pc_state_off": "बंद",
        "apps_header": "सहेजे गए ऐप्स",
        "btn_add_app": "+ ऐप जोड़ें (.exe)",
        "btn_launch": "चलाएँ",
        "btn_stop": "रोकें",
        "btn_shortcut": "शॉर्टकट",
        "btn_remove": "हटाएँ",
        "status_running": "चालू है",
        "status_idle": "तैयार",
        "empty_apps": "अभी कोई ऐप नहीं जोड़ा गया।\n'+ ऐप जोड़ें (.exe)' पर क्लिक करें।",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Firefox प्रोफ़ाइल",
        "adapter_generic_env": "सामान्य प्रॉक्सी",
        "settings_general": "सामान्य सेटिंग्स",
        "chk_autostart": "Windows शुरू होने पर अपने आप खुले",
        "settings_lang": "भाषा चुनें (तुरंत लागू)",
        "btn_reset_all": "सभी सेटिंग्स हटाएँ और रीसेट करें",
        "reset_confirm_title": "सभी सेटिंग्स रीसेट करें",
        "reset_confirm_msg": "यह Windows प्रॉक्सी बंद करेगा, ऑटो-स्टार्ट हटाएगा, Discord सेटिंग साफ़ करेगा और सभी प्रोफ़ाइल रीसेट करेगा।\n\nक्या आप जारी रखना चाहते हैं?",
        "reset_done_title": "रीसेट पूरा हुआ",
        "reset_done_msg": "सभी बदलाव पूरी तरह हटा दिए गए हैं।",
        "shortcut_created_title": "शॉर्टकट बन गया",
        "shortcut_created_msg": "डेस्कटॉप शॉर्टकट बनाया गया:\n{path}",
        "already_running_title": "ऐप पहले से चल रहा है",
        "already_running_msg": "{name} अभी खुला है। क्या इसे बंद करके Veyl के साथ फिर से शुरू करें?",
        "file_missing_title": "फ़ाइल नहीं मिली",
        "file_missing_msg": "चुनी गई फ़ाइल अब मौजूद नहीं है:\n{path}",
        "pick_exe_title": ".exe फ़ाइल चुनें",
        "btn_clear_log": "लॉग साफ़ करें",
        "log_ready": "तैयार। लोकल इंजन शुरू (पोर्ट {port}, रणनीति: {strategy})।",
        "log_launched": "शुरू किया गया: {name} ({adapter})",
        "log_stopped": "रोका गया: {name}",
        "log_whole_pc_on": "पूरा PC मोड चालू (127.0.0.1:{port})।",
        "log_whole_pc_off": "पूरा PC मोड बंद (सीधा इंटरनेट)।",
        "log_reset": "सभी सेटिंग्स हटा दी गईं और डिफ़ॉल्ट स्थिति बहाल हो गई।",
        "help_title": "Veyl का उपयोग कैसे करें?",
        "help_body": (
            "1. एकल ऐप मोड\n"
            "'+ ऐप जोड़ें (.exe)' पर क्लिक करके कोई भी प्रोग्राम चुनें (जैसे Discord, Chrome, Firefox)।\n"
            "'चलाएँ' से खोलें, 'रोकें' से बंद करें या 'शॉर्टकट' से डेस्कटॉप पर आइकन बनाएँ।\n\n"
            "2. पूरा PC मोड\n"
            "ऊपर के गोल स्विच को दाईं ओर (हरा) करें ताकि पूरा PC Veyl से चले। बंद करते ही इंटरनेट तुरंत सामान्य हो जाता है।\n\n"
            "3. सेटिंग्स और भाषा\n"
            "Windows स्टार्टअप चालू करें और बिना रीस्टार्ट किए 10 भाषाओं में से चुनें।\n\n"
            "4. रीसेट (लाल बटन)\n"
            "नीचे बाईं ओर का लाल बटन एक क्लिक में सभी बदलाव हटा देता है।"
        ),
        "help_close": "समझ गया",
        "update_available": "नया संस्करण उपलब्ध है: {version}",
        "btn_download_update": "डाउनलोड",
    },
    "ar": {
        "app_title": "Veyl",
        "tab_apps": "التطبيقات",
        "tab_settings": "الإعدادات",
        "tab_logs": "سجل الاتصال",
        "proxy_status_on": "نشط • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "متوقف",
        "whole_pc_title": "وضع كامل الجهاز",
        "whole_pc_desc": "عند التفعيل، تمر جميع تطبيقات ويندوز عبر المحرك المشفر المحلي. عند الإيقاف تعود الشبكة لوضعها الطبيعي فوراً.",
        "whole_pc_state_on": "مفعّل",
        "whole_pc_state_off": "متوقف",
        "apps_header": "التطبيقات المحفوظة",
        "btn_add_app": "+ إضافة تطبيق (.exe)",
        "btn_launch": "تشغيل",
        "btn_stop": "إيقاف",
        "btn_shortcut": "اختصار",
        "btn_remove": "حذف",
        "status_running": "قيد التشغيل",
        "status_idle": "جاهز",
        "empty_apps": "لم تتم إضافة تطبيقات بعد.\nاضغط '+ إضافة تطبيق (.exe)' لاختيار أي برنامج.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "ملف Firefox",
        "adapter_generic_env": "بروكسي عام",
        "settings_general": "الإعدادات العامة",
        "chk_autostart": "التشغيل التلقائي عند بدء تشغيل ويندوز",
        "settings_lang": "اختيار اللغة (تطبيق فوري)",
        "btn_reset_all": "إزالة جميع الإعدادات وإعادة التعيين",
        "reset_confirm_title": "إعادة تعيين الإعدادات",
        "reset_confirm_msg": "سيتم إيقاف بروكسي ويندوز وإزالة التشغيل التلقائي وتنظيف إعدادات Discord وحذف الملفات المحفوظة.\n\nهل تريد المتابعة؟",
        "reset_done_title": "تمت إعادة التعيين",
        "reset_done_msg": "تمت إزالة جميع التعديلات بالكامل وعاد جهازك للإعدادات الافتراضية.",
        "shortcut_created_title": "تم إنشاء الاختصار",
        "shortcut_created_msg": "تم إنشاء اختصار على سطح المكتب:\n{path}",
        "already_running_title": "التطبيق قيد التشغيل",
        "already_running_msg": "{name} مفتوح حالياً. هل تريد إغلاقه وإعادة تشغيله عبر Veyl؟",
        "file_missing_title": "الملف غير موجود",
        "file_missing_msg": "الملف المحدد لم يعد موجوداً:\n{path}",
        "pick_exe_title": "اختر ملف .exe",
        "btn_clear_log": "مسح السجل",
        "log_ready": "جاهز. تم تشغيل المحرك المحلي (منفذ {port}، الاستراتيجية: {strategy}).",
        "log_launched": "تم التشغيل: {name} ({adapter})",
        "log_stopped": "تم الإيقاف: {name}",
        "log_whole_pc_on": "تم تفعيل وضع كامل الجهاز (127.0.0.1:{port}).",
        "log_whole_pc_off": "تم إيقاف وضع كامل الجهاز (إنترنت مباشر).",
        "log_reset": "تمت إزالة جميع الإعدادات واستعادة الوضع الافتراضي.",
        "help_title": "كيف تستخدم Veyl؟",
        "help_body": (
            "1. وضع التطبيق المحدد\n"
            "اضغط '+ إضافة تطبيق (.exe)' واختر أي برنامج (مثل Discord أو Chrome أو Firefox).\n"
            "استخدم 'تشغيل' للفتح، 'إيقاف' للإغلاق، أو 'اختصار' لإضافة أيقونة على سطح المكتب.\n\n"
            "2. وضع كامل الجهاز\n"
            "حرّك المفتاح الدائري العلوي لليمين (أخضر) لتشغيل كل تطبيقات الجهاز عبر Veyl. عند الإيقاف يعود الإنترنت لوضعه الطبيعي فوراً.\n\n"
            "3. الإعدادات واللغة\n"
            "فعّل التشغيل التلقائي مع ويندوز وبدّل بين 10 لغات فوراً بدون إعادة تشغيل.\n\n"
            "4. إعادة التعيين (الزر الأحمر)\n"
            "الزر الأحمر أسفل اليسار يزيل جميع التعديلات بضغطة واحدة."
        ),
        "help_close": "حسناً",
        "update_available": "يتوفر إصدار جديد: {version}",
        "btn_download_update": "تنزيل",
    },
    "pt": {
        "app_title": "Veyl",
        "tab_apps": "Aplicativos",
        "tab_settings": "Configurações",
        "tab_logs": "Registro",
        "proxy_status_on": "Ativo • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Parado",
        "whole_pc_title": "Modo de Tráfego do PC Inteiro",
        "whole_pc_desc": "Quando ativado, todos os aplicativos do Windows usam o motor criptografado local. Ao desativar, a rede volta ao normal imediatamente.",
        "whole_pc_state_on": "ATIVADO",
        "whole_pc_state_off": "DESATIVADO",
        "apps_header": "Aplicativos salvos",
        "btn_add_app": "+ Adicionar app (.exe)",
        "btn_launch": "Iniciar",
        "btn_stop": "Parar",
        "btn_shortcut": "Atalho",
        "btn_remove": "Remover",
        "status_running": "Em execução",
        "status_idle": "Pronto",
        "empty_apps": "Nenhum aplicativo adicionado.\nClique em '+ Adicionar app (.exe)' para escolher um programa.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Perfil Firefox",
        "adapter_generic_env": "Proxy Genérico",
        "settings_general": "Configurações Gerais",
        "chk_autostart": "Iniciar automaticamente com o Windows",
        "settings_lang": "Idioma (Aplicação Instantânea)",
        "btn_reset_all": "Remover todas as configurações e redefinir",
        "reset_confirm_title": "Redefinir Tudo",
        "reset_confirm_msg": "Isso desativará o proxy do Windows, removerá a inicialização automática, limpará o Discord e redefinirá os perfis.\n\nDeseja continuar?",
        "reset_done_title": "Redefinição Concluída",
        "reset_done_msg": "Todas as alterações foram removidas. Sua rede voltou ao padrão.",
        "shortcut_created_title": "Atalho Criado",
        "shortcut_created_msg": "Atalho criado na área de trabalho:\n{path}",
        "already_running_title": "Aplicativo já aberto",
        "already_running_msg": "{name} já está em execução. Fechar e reiniciar com Veyl?",
        "file_missing_title": "Arquivo não encontrado",
        "file_missing_msg": "O arquivo selecionado não existe mais:\n{path}",
        "pick_exe_title": "Selecionar arquivo .exe",
        "btn_clear_log": "Limpar Registro",
        "log_ready": "Pronto. Motor local iniciado (porta {port}, estratégia: {strategy}).",
        "log_launched": "Iniciado: {name} ({adapter})",
        "log_stopped": "Parado: {name}",
        "log_whole_pc_on": "Modo PC Inteiro ATIVADO (127.0.0.1:{port}).",
        "log_whole_pc_off": "Modo PC Inteiro DESATIVADO (internet direta).",
        "log_reset": "Todas as configurações foram removidas e restauradas.",
        "help_title": "Como usar o Veyl?",
        "help_body": (
            "1. Modo por Aplicativo\n"
            "Clique em '+ Adicionar app (.exe)' e escolha qualquer programa (Discord, Chrome, Firefox).\n"
            "Use 'Iniciar' para abrir, 'Parar' para fechar ou 'Atalho' para criar um atalho na área de trabalho.\n\n"
            "2. Modo PC Inteiro\n"
            "Deslize o botão circular superior para a direita (verde) para aplicar o Veyl a todo o PC. "
            "Ao desligar ou fechar o Veyl, sua internet volta ao normal imediatamente.\n\n"
            "3. Configurações e Idioma\n"
            "Ative o início com o Windows e troque entre 10 idiomas instantaneamente sem reiniciar.\n\n"
            "4. Redefinição (Botão Vermelho)\n"
            "O botão vermelho no canto inferior esquerdo remove todas as alterações em um clique."
        ),
        "help_close": "Entendi",
        "update_available": "Nova versão disponível: {version}",
        "btn_download_update": "Baixar",
    },
    "ru": {
        "app_title": "Veyl",
        "tab_apps": "Приложения",
        "tab_settings": "Настройки",
        "tab_logs": "Журнал",
        "proxy_status_on": "Активен • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Остановлен",
        "whole_pc_title": "Режим для всего ПК",
        "whole_pc_desc": "При включении весь трафик Windows (Chrome, Edge и др.) идёт через локальный движок. При выключении сеть мгновенно возвращается в обычный режим.",
        "whole_pc_state_on": "ВКЛ",
        "whole_pc_state_off": "ВЫКЛ",
        "apps_header": "Сохранённые приложения",
        "btn_add_app": "+ Добавить (.exe)",
        "btn_launch": "Запустить",
        "btn_stop": "Остановить",
        "btn_shortcut": "Ярлык",
        "btn_remove": "Удалить",
        "status_running": "Работает",
        "status_idle": "Готово",
        "empty_apps": "Приложения не добавлены.\nНажмите «+ Добавить (.exe)», чтобы выбрать программу.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Профиль Firefox",
        "adapter_generic_env": "Общий прокси",
        "settings_general": "Основные настройки",
        "chk_autostart": "Запускать автоматически вместе с Windows",
        "settings_lang": "Язык интерфейса (мгновенно)",
        "btn_reset_all": "Удалить все настройки и сбросить",
        "reset_confirm_title": "Сбросить все настройки",
        "reset_confirm_msg": "Прокси Windows будет выключен, автозапуск удалён, настройки Discord очищены, а профили сброшены.\n\nПродолжить?",
        "reset_done_title": "Сброс завершён",
        "reset_done_msg": "Все изменения полностью удалены. Сетевые настройки возвращены по умолчанию.",
        "shortcut_created_title": "Ярлык создан",
        "shortcut_created_msg": "Ярлык создан на рабочем столе:\n{path}",
        "already_running_title": "Приложение уже запущено",
        "already_running_msg": "{name} уже работает. Закрыть и перезапустить через Veyl?",
        "file_missing_title": "Файл не найден",
        "file_missing_msg": "Выбранный файл больше не существует:\n{path}",
        "pick_exe_title": "Выберите .exe файл",
        "btn_clear_log": "Очистить журнал",
        "log_ready": "Готово. Локальный движок запущен (порт {port}, стратегия: {strategy}).",
        "log_launched": "Запущено: {name} ({adapter})",
        "log_stopped": "Остановлено: {name}",
        "log_whole_pc_on": "Режим всего ПК ВКЛЮЧЁН (127.0.0.1:{port}).",
        "log_whole_pc_off": "Режим всего ПК ВЫКЛЮЧЕН (прямой интернет).",
        "log_reset": "Все настройки удалены и возвращены к значениям Windows по умолчанию.",
        "help_title": "Как пользоваться Veyl?",
        "help_body": (
            "1. Режим для отдельных приложений\n"
            "Нажмите «+ Добавить (.exe)» и выберите любую программу (Discord, Chrome, Firefox).\n"
            "Используйте «Запустить» для старта, «Остановить» для закрытия или «Ярлык» для создания ярлыка на рабочем столе.\n\n"
            "2. Режим для всего ПК\n"
            "Переведите верхний переключатель вправо (зелёный), чтобы направить весь трафик Windows через Veyl. "
            "При выключении или закрытии программы сеть мгновенно вернётся в обычный режим.\n\n"
            "3. Настройки и язык\n"
            "Включите автозапуск с Windows и переключайте любой из 10 языков мгновенно без перезапуска.\n\n"
            "4. Сброс (Красная кнопка)\n"
            "Красная кнопка слева внизу одним нажатием отменяет все изменения Veyl."
        ),
        "help_close": "Понятно",
        "update_available": "Доступна новая версия: {version}",
        "btn_download_update": "Скачать",
    },
    "de": {
        "app_title": "Veyl",
        "tab_apps": "Anwendungen",
        "tab_settings": "Einstellungen",
        "tab_logs": "Protokoll",
        "proxy_status_on": "Aktiv • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Gestoppt",
        "whole_pc_title": "Gesamter PC-Verkehr",
        "whole_pc_desc": "Wenn aktiviert, nutzen alle Windows-Apps die lokale verschlüsselte Engine. Beim Deaktivieren wird das normale Netzwerk sofort wiederhergestellt.",
        "whole_pc_state_on": "AN",
        "whole_pc_state_off": "AUS",
        "apps_header": "Gespeicherte Anwendungen",
        "btn_add_app": "+ App hinzufügen (.exe)",
        "btn_launch": "Starten",
        "btn_stop": "Stoppen",
        "btn_shortcut": "Verknüpfung",
        "btn_remove": "Entfernen",
        "status_running": "Läuft",
        "status_idle": "Bereit",
        "empty_apps": "Noch keine Apps hinzugefügt.\nKlicke auf '+ App hinzufügen (.exe)'.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Firefox-Profil",
        "adapter_generic_env": "Standard-Proxy",
        "settings_general": "Allgemeine Einstellungen",
        "chk_autostart": "Automatisch mit Windows starten",
        "settings_lang": "Sprache (Sofort wirksam)",
        "btn_reset_all": "Alle Einstellungen entfernen & zurücksetzen",
        "reset_confirm_title": "Alle Einstellungen zurücksetzen",
        "reset_confirm_msg": "Der Windows-Proxy wird deaktiviert, Autostart entfernt, Discord bereinigt und alle Profile zurückgesetzt.\n\nFortfahren?",
        "reset_done_title": "Zurückgesetzt",
        "reset_done_msg": "Alle Änderungen wurden vollständig entfernt.",
        "shortcut_created_title": "Verknüpfung erstellt",
        "shortcut_created_msg": "Desktop-Verknüpfung erstellt:\n{path}",
        "already_running_title": "App läuft bereits",
        "already_running_msg": "{name} läuft bereits. Schließen und mit Veyl neu starten?",
        "file_missing_title": "Datei nicht gefunden",
        "file_missing_msg": "Die ausgewählte Datei existiert nicht mehr:\n{path}",
        "pick_exe_title": ".exe-Datei auswählen",
        "btn_clear_log": "Protokoll leeren",
        "log_ready": "Bereit. Lokale Engine aktiv (Port {port}, Strategie: {strategy}).",
        "log_launched": "Gestartet: {name} ({adapter})",
        "log_stopped": "Gestoppt: {name}",
        "log_whole_pc_on": "Gesamter PC-Modus AKTIVIERT (127.0.0.1:{port}).",
        "log_whole_pc_off": "Gesamter PC-Modus DEAKTIVIERT (direktes Internet).",
        "log_reset": "Alle Einstellungen wurden entfernt und auf Windows-Standard zurückgesetzt.",
        "help_title": "Wie funktioniert Veyl?",
        "help_body": (
            "1. Einzel-App-Modus\n"
            "Klicke auf '+ App hinzufügen (.exe)' und wähle ein beliebiges Programm (z. B. Discord, Chrome, Firefox).\n"
            "Mit 'Starten' öffnen, mit 'Stoppen' schließen oder mit 'Verknüpfung' direkt auf dem Desktop anlegen.\n\n"
            "2. Gesamter PC-Modus\n"
            "Schiebe den runden Schalter oben nach rechts (grün), um alle Windows-Apps über Veyl laufen zu lassen. "
            "Beim Ausschalten oder Schließen kehrt dein Internet sofort zum Normalzustand zurück.\n\n"
            "3. Einstellungen & Sprache\n"
            "Aktiviere den Windows-Autostart oder wechsle sofort zwischen 10 Sprachen ohne Neustart.\n\n"
            "4. Notfall-Reset (Roter Button)\n"
            "Der rote Button unten links entfernt alle Änderungen von Veyl mit einem Klick."
        ),
        "help_close": "Verstanden",
        "update_available": "Neue Version verfügbar: {version}",
        "btn_download_update": "Herunterladen",
    },
    "fr": {
        "app_title": "Veyl",
        "tab_apps": "Applications",
        "tab_settings": "Paramètres",
        "tab_logs": "Journal",
        "proxy_status_on": "Actif • 127.0.0.1:{port} ({strategy})",
        "proxy_status_off": "Arrêté",
        "whole_pc_title": "Mode Trafic de tout le PC",
        "whole_pc_desc": "Une fois activé, toutes les applications Windows passent par le moteur chiffré local. La désactivation restaure immédiatement la connexion normale.",
        "whole_pc_state_on": "ACTIVÉ",
        "whole_pc_state_off": "DÉSACTIVÉ",
        "apps_header": "Applications enregistrées",
        "btn_add_app": "+ Ajouter (.exe)",
        "btn_launch": "Démarrer",
        "btn_stop": "Arrêter",
        "btn_shortcut": "Raccourci",
        "btn_remove": "Supprimer",
        "status_running": "Actif",
        "status_idle": "Prêt",
        "empty_apps": "Aucune application ajoutée.\nCliquez sur '+ Ajouter (.exe)' pour choisir un programme.",
        "adapter_discord": "Discord • TLS 1.3",
        "adapter_chromium": "Chromium / Electron",
        "adapter_firefox": "Profil Firefox",
        "adapter_generic_env": "Proxy générique",
        "settings_general": "Paramètres généraux",
        "chk_autostart": "Démarrer automatiquement avec Windows",
        "settings_lang": "Langue (Application instantanée)",
        "btn_reset_all": "Supprimer tous les paramètres et réinitialiser",
        "reset_confirm_title": "Tout réinitialiser",
        "reset_confirm_msg": "Le proxy Windows sera désactivé, le démarrage auto supprimé, Discord nettoyé et les profils réinitialisés.\n\nContinuer ?",
        "reset_done_title": "Réinitialisation terminée",
        "reset_done_msg": "Toutes les modifications ont été supprimées. Votre réseau est revenu par défaut.",
        "shortcut_created_title": "Raccourci créé",
        "shortcut_created_msg": "Raccourci créé sur le bureau :\n{path}",
        "already_running_title": "Application déjà ouverte",
        "already_running_msg": "{name} est déjà en cours d'exécution. Fermer et relancer avec Veyl ?",
        "file_missing_title": "Fichier introuvable",
        "file_missing_msg": "Le fichier sélectionné n'existe plus :\n{path}",
        "pick_exe_title": "Sélectionner un fichier .exe",
        "btn_clear_log": "Effacer le journal",
        "log_ready": "Prêt. Moteur local démarré (port {port}, stratégie : {strategy}).",
        "log_launched": "Démarré : {name} ({adapter})",
        "log_stopped": "Arrêté : {name}",
        "log_whole_pc_on": "Mode Tout le PC ACTIVÉ (127.0.0.1:{port}).",
        "log_whole_pc_off": "Mode Tout le PC DÉSACTIVÉ (internet direct).",
        "log_reset": "Tous les paramètres ont été supprimés et restaurés par défaut.",
        "help_title": "Comment utiliser Veyl ?",
        "help_body": (
            "1. Mode par application\n"
            "Cliquez sur '+ Ajouter (.exe)' pour choisir un programme (Discord, Chrome, Firefox).\n"
            "Utilisez 'Démarrer' pour lancer, 'Arrêter' pour fermer ou 'Raccourci' pour créer une icône sur le bureau.\n\n"
            "2. Mode Tout le PC\n"
            "Faites glisser le bouton rond supérieur vers la droite (vert) pour appliquer Veyl à tout le PC. "
            "En le désactivant ou en fermant Veyl, votre connexion redevient normale immédiatement.\n\n"
            "3. Paramètres et langue\n"
            "Activez le démarrage automatique avec Windows et changez instantanément parmi 10 langues sans redémarrer.\n\n"
            "4. Réinitialisation (Bouton rouge)\n"
            "Le bouton rouge en bas à gauche annule toutes les modifications en un clic."
        ),
        "help_close": "Compris",
        "update_available": "Nouvelle version disponible : {version}",
        "btn_download_update": "Télécharger",
    },
}


def tr(lang: str, key: str, **kwargs) -> str:
    table = TRANSLATIONS.get(lang) or TRANSLATIONS["en"]
    text = table.get(key) or TRANSLATIONS["en"].get(key) or key
    return text.format(**kwargs) if kwargs else text
