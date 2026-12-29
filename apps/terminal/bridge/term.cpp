/* Konsole's terminal, inside our window.
 *
 * The emulator is Konsole's own component (konsolepart), so everything that
 * runs in Konsole runs here. Python has no binding for it, and this is the
 * smallest one that works: C functions that engine.py calls through ctypes.
 * Public KDE API only, compiled on the machine it runs on.
 */
#include <KActionCollection>
#include <KParts/ReadOnlyPart>
#include <KPluginFactory>
#include <KPluginMetaData>
#include <KWindowEffects>
#include <QAction>
#include <QApplication>
#include <QDir>
#include <QIcon>
#include <QKeyEvent>
#include <QMargins>
#include <QScreen>
#include <QWidget>
#include <QWindow>
#include <kde_terminal_interface.h>
#ifdef HAVE_LAYER_SHELL
#include <LayerShellQt/Window>
#endif

using Tell = void (*)(void *term, int what, const char *text);
using Keep = int (*)(int key, int modifiers);
enum { Closed, Folder, Title, Activity, Asked };

static KParts::ReadOnlyPart *of(void *p) { return static_cast<KParts::ReadOnlyPart *>(p); }
static TerminalInterface *term(void *p) { return qobject_cast<TerminalInterface *>(of(p)); }
static int put(const QString &s, char *out, int size)
{
    const QByteArray b = s.toUtf8();
    if (b.size() >= size)
        return 0;
    memcpy(out, b.constData(), b.size() + 1);
    return 1;
}

/* Turns the part's one signal with a reference argument into our callback:
 * a key that Python wants for itself is not swallowed by the terminal. */
class Keys : public QObject
{
    Q_OBJECT
public:
    Keys(QObject *part, Keep k) : QObject(part), keep(k)
    {
        connect(part, SIGNAL(overrideShortcut(QKeyEvent*,bool&)), this, SLOT(asked(QKeyEvent*,bool&)));
    }
    Keep keep;
public Q_SLOTS:
    void asked(QKeyEvent *e, bool &override)
    {
        if (keep(e->key(), int(e->modifiers())))
            override = false;
    }
};

/* The part's own signals reach us by name, because its header is not public. */
class Ears : public QObject
{
    Q_OBJECT
public:
    Ears(QObject *part, Tell t) : QObject(part), who(part), tell(t)
    {
        connect(part, SIGNAL(currentDirectoryChanged(QString)), this, SLOT(folder(QString)));
        connect(part, SIGNAL(setWindowCaption(QString)), this, SLOT(title(QString)));
        connect(part, SIGNAL(activityDetected()), this, SLOT(activity()));
    }
    QObject *who;
    Tell tell;
public Q_SLOTS:
    void folder(const QString &s) { tell(who, Folder, s.toUtf8().constData()); }
    void title(const QString &s) { tell(who, Title, s.toUtf8().constData()); }
    void activity() { tell(who, Activity, ""); }
};

static QList<QAction *> actions(KXMLGUIClient *c)
{
    QList<QAction *> out = c->actionCollection()->actions();
    for (KXMLGUIClient *k : c->childClients())
        out += actions(k);
    return out;
}

extern "C" {
void *term_new(QWidget *parent, Tell tell, Keep keep)
{
    const auto got = KPluginFactory::instantiatePlugin<KParts::ReadOnlyPart>(KPluginMetaData(QStringLiteral("kf6/parts/konsolepart")), parent, {});
    if (!got || !qobject_cast<TerminalInterface *>(got.plugin)) {
        qWarning("konsolepart: %s", qPrintable(got.errorString));
        return nullptr;
    }
    KParts::ReadOnlyPart *p = got.plugin;
    new Keys(p, keep);
    new Ears(p, tell);
    /* before the widgets go, so the tab can close in good order */
    QObject::connect(p, &QObject::destroyed, p, [p, tell] { tell(p, Closed, ""); }, Qt::DirectConnection);
    return p;
}
void *term_widget(void *p) { return of(p)->widget(); }
/* args: each one ended by \0, the list by an empty one; none: the shell */
void term_start(void *p, const char *dir, const char *args)
{
    QStringList l;
    for (; *args; args += strlen(args) + 1)
        l << QString::fromUtf8(args);
    if (l.isEmpty()) {
        term(p)->showShellInDir(QString::fromUtf8(dir));
        return;
    }
    const QString was = QDir::currentPath();
    QDir::setCurrent(QString::fromUtf8(dir));
    term(p)->startProgram(l.first(), l);
    QDir::setCurrent(was);
}
int term_profile(void *p, const char *name) { return term(p)->setCurrentProfile(QString::fromUtf8(name)); }
void term_type(void *p, const char *text) { term(p)->sendInput(QString::fromUtf8(text)); }
int term_pid(void *p) { return term(p)->terminalProcessId(); }
int term_front(void *p) { return term(p)->foregroundProcessId(); }
int term_front_name(void *p, char *out, int size) { return put(term(p)->foregroundProcessName(), out, size); }
int term_folder(void *p, char *out, int size) { return put(term(p)->currentWorkingDirectory(), out, size); }
void term_watch(void *p, int on) { QMetaObject::invokeMethod(of(p), "setMonitorActivityEnabled", Q_ARG(bool, on != 0)); }
/* One of Konsole's own actions, by its name. */
int term_do(void *p, const char *name)
{
    for (QAction *a : actions(of(p)))
        if (a->objectName() == QLatin1String(name)) {
            a->trigger();
            return 1;
        }
    return 0;
}
/* Its menu stays, but what is the window's business goes to the window. And the
 * keys are ours to give out: two owners of one key means neither works. Konsole
 * sets its own again when the menu first opens, so they are watched. */
void term_adopt(void *p, Tell tell)
{
    static const QStringList ours{QStringLiteral("split-view-left-right"), QStringLiteral("split-view-top-bottom"), QStringLiteral("edit-current-profile"), QStringLiteral("close-session")};
    for (QAction *a : actions(of(p))) {
        const QString name = a->objectName();
        const bool hide = name.endsWith(QLatin1String("-profile")) && !ours.contains(name);
        const auto tame = [a, hide] {
            if (!a->shortcuts().isEmpty())
                a->setShortcuts({});
            if (hide && a->isVisible())
                a->setVisible(false);
        };
        tame();
        QObject::connect(a, &QAction::changed, a, tame);
        if (!ours.contains(name))
            continue;
        QObject::disconnect(a, &QAction::triggered, nullptr, nullptr);
        QObject::connect(a, &QAction::triggered, a, [p, tell, name] { tell(p, Asked, name.toUtf8().constData()); }, Qt::QueuedConnection);
        if (name == QLatin1String("edit-current-profile")) {
            a->setText(QStringLiteral("Customise"));
            a->setIcon(QIcon::fromTheme(QStringLiteral("configure")));
        }
    }
}
void term_close(void *p) { delete of(p); }
void term_blur(QWidget *window, int on)
{
    if (window->windowHandle())
        KWindowEffects::enableBlurBehind(window->windowHandle(), on != 0);
}
/* The terminal that comes down from the top edge, over everything. */
int term_drop(QWidget *window, int width, int height)
{
#ifdef HAVE_LAYER_SHELL
    if (!QGuiApplication::platformName().startsWith(QLatin1String("wayland")))
        return 0;
    window->setAttribute(Qt::WA_NativeWindow);
    window->winId();
    auto *l = LayerShellQt::Window::get(window->windowHandle());
    if (!l)
        return 0;
    l->setLayer(LayerShellQt::Window::LayerTop);
    l->setAnchors(LayerShellQt::Window::AnchorTop);
    l->setExclusiveZone(0);
    l->setScope(QStringLiteral("sudosoc-terminal"));
    l->setKeyboardInteractivity(LayerShellQt::Window::KeyboardInteractivityOnDemand);
    l->setActivateOnShow(true);
    window->resize(width, height);
    return 1;
#else
    Q_UNUSED(window) Q_UNUSED(width) Q_UNUSED(height)
    return 0;
#endif
}
}
#include "term.moc"
