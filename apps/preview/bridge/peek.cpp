// Space in the file manager shows the file. Dolphin has no word for "a key was
// pressed here", but it loads every library that draws small marks on icons, and
// this is one. It draws none: it listens for the key, remembers what is chosen,
// and calls sudosoc-preview.
//
// Space still belongs to Dolphin when nothing is chosen, when a name is being
// typed, and in the middle of typing a name to jump to it.
#include <KFileItem>
#include <KOverlayIconPlugin>
#include <QApplication>
#include <QElapsedTimer>
#include <QHash>
#include <QKeyEvent>
#include <QLineEdit>
#include <QPlainTextEdit>
#include <QPluginLoader>
#include <QPointer>
#include <QProcess>
#include <QTextEdit>
#include <QUrl>
#include <QWidget>

class Peek : public QObject
{
    Q_OBJECT
public:
    explicit Peek(QObject *up) : QObject(up) { qApp->installEventFilter(this); }

    bool eventFilter(QObject *o, QEvent *e) override
    {
        if (e->type() == QEvent::Show || e->type() == QEvent::FocusIn) {
            meet(o);
            return false;
        }
        if (e->type() != QEvent::ShortcutOverride && e->type() != QEvent::KeyPress)
            return false;
        auto *k = static_cast<QKeyEvent *>(e);
        QWidget *w = QApplication::focusWidget();
        QObject *v = view(w);
        if (!v)
            return false;
        if (k->key() != Qt::Key_Space) {
            if (e->type() == QEvent::KeyPress && k->text().size() == 1 && k->text().at(0).isPrint())
                m_typed.start();
            return false;
        }
        if (k->modifiers() != Qt::NoModifier || k->isAutoRepeat() || (m_typed.isValid() && m_typed.elapsed() < 1500)
            || qobject_cast<QLineEdit *>(w) || qobject_cast<QTextEdit *>(w) || qobject_cast<QPlainTextEdit *>(w))
            return false;
        const QStringList files = m_chosen.value(v);
        if (files.isEmpty())
            return false;
        if (e->type() == QEvent::ShortcutOverride) { // otherwise it is a shortcut of Dolphin
            e->accept();
            return true;
        }
        // The key goes through several objects on its way; once is enough.
        if (!m_last.isValid() || m_last.elapsed() > 250)
            QProcess::startDetached(QStringLiteral("sudosoc-preview"), files);
        m_last.start();
        return true;
    }

private Q_SLOTS:
    void chosen(const KFileItemList &l)
    {
        QStringList f;
        for (const KFileItem &i : l)
            if (const QString p = i.localPath(); !p.isEmpty() && f.size() < 500)
                f << p;
        m_chosen[sender()] = f;
    }
    void gone(QObject *v) { m_chosen.remove(v); }

private:
    static QObject *view(QObject *o)
    {
        for (; o; o = o->parent())
            if (o->inherits("DolphinView"))
                return o;
        return nullptr;
    }
    void meet(QObject *o)
    {
        QObject *v = view(o);
        if (!v || m_chosen.contains(v))
            return;
        m_chosen.insert(v, {});
        connect(v, SIGNAL(selectionChanged(KFileItemList)), this, SLOT(chosen(KFileItemList)));
        connect(v, &QObject::destroyed, this, &Peek::gone);
    }
    QHash<QObject *, QStringList> m_chosen;
    QElapsedTimer m_typed, m_last;
};

class PeekPlugin : public KOverlayIconPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.kde.overlayicon.sudosoc.peek")
public:
    PeekPlugin()
    {
        // One for each view is made; one listener is enough.
        if (qApp && !qApp->property("sudosoc-peek").toBool() && QCoreApplication::applicationName() == QLatin1String("dolphin")) {
            qApp->setProperty("sudosoc-peek", true);
            // The view that made this goes when its tab closes, and would take
            // the code of the listener with it.
            QPluginLoader keep(QStringLiteral("/usr/lib/qt6/plugins/kf6/overlayicon/sudosoc-peek.so"));
            keep.setLoadHints(QLibrary::PreventUnloadHint);
            keep.load();
            new Peek(qApp);
        }
    }
    QStringList getOverlays(const QUrl &) override { return {}; }
};
#include "peek.moc"
