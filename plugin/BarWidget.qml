import QtQuick
import Quickshell
import qs.Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "koffforall.startup-apps"
  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  LanguagePreference { id: lang; path: Quickshell.env("HOME") + "/.config/omarchy-startup-apps/language" }
  LanguageStrings { id: strings; preference: lang.value; directory: Qt.resolvedUrl("i18n") }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "󱓞"
    tooltipText: strings.t("tooltip") + " · " + strings.t("languageHint")
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.LeftButton)
        Quickshell.execDetached(["foot", "-e", "omarchy-startup-apps"])
      else if (mouseButton === Qt.RightButton)
        Quickshell.execDetached(["foot", "-e", "omarchy-startup-apps", "--language"])
    }
  }
}
