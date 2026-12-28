/* Plasma's own settings panels, inside our window.
 *
 * A panel is a plugin that KDE's kcmutils knows how to load, and Python has
 * no binding for it. This is the smallest one that works: a handful of C
 * functions that pages/panel.py calls through ctypes. It uses only public,
 * stable KDE API and is compiled on the machine it runs on.
 *
 * A panel is handed over as the QWidget that shows it; what it reports
 * (something changed, nothing to save) comes back through a callback.
 */
#include <KCModule>
#include <KCModuleLoader>
#include <KPluginMetaData>
#include <QWidget>

using Changed = void (*)(void *panel, int needsSave, int isDefault);
static KCModule *of(void *p) { return static_cast<KCModule *>(p); }

extern "C" {
void *kcm_load(const char *path, QWidget *parent, Changed tell)
{
    const KPluginMetaData meta(QString::fromUtf8(path));
    if (!meta.isValid())
        return nullptr;
    KCModule *m = KCModuleLoader::loadModule(meta, parent);
    if (!m)
        return nullptr;
    const auto say = [m, tell] { tell(m, m->needsSave(), m->representsDefaults()); };
    QObject::connect(m, &KCModule::needsSaveChanged, m, say);
    QObject::connect(m, &KCModule::representsDefaultsChanged, m, say);
    return m;
}
void *kcm_widget(void *p) { return of(p)->widget(); }
int kcm_buttons(void *p) { return int(of(p)->buttons()); }
void kcm_reset(void *p) { of(p)->load(); }
void kcm_save(void *p) { of(p)->save(); }
void kcm_defaults(void *p) { of(p)->defaults(); }
void kcm_close(void *p) { of(p)->deleteLater(); }
/* name and comment in the user's language, for tabs and the search */
int kcm_describe(const char *path, char *out, int size)
{
    const KPluginMetaData m(QString::fromUtf8(path));
    const QByteArray s = (m.name() + QLatin1Char('\n') + m.description() + QLatin1Char('\n') + m.value(QStringLiteral("X-KDE-Keywords")) + QLatin1Char('\n') + m.iconName()).toUtf8();
    if (!m.isValid() || s.size() >= size)
        return 0;
    memcpy(out, s.constData(), s.size() + 1);
    return 1;
}
}
