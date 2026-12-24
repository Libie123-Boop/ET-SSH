#!/system/bin/sh

ui_print "- ET-SSH: easytier-sshd (EasyTier + embedded SSH, single process)"

chmod 0755 "$MODPATH/bin/easytier-sshd" \
    "$MODPATH/scripts/etsshctl" "$MODPATH/service.sh" \
    "$MODPATH/action.sh" "$MODPATH/uninstall.sh" "$MODPATH/customize.sh" 2>/dev/null
chmod 0644 "$MODPATH/module.prop" "$MODPATH/defaults/easytier.toml" \
    "$MODPATH/webroot/index.html" 2>/dev/null

if sh "$MODPATH/scripts/etsshctl" init; then
    ui_print "- 数据目录 /data/adb/etssh 已就绪"
else
    ui_print "- [!] 数据目录初始化失败，请查看上面的报错"
fi

ui_print "- 重启后打开模块 WebUI 或运行 action.sh"
ui_print "- 默认只有密钥登录；在 WebUI 填好 EasyTier 配置并加入 SSH 公钥"
