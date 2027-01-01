// What QML has no word for: glass. KWin blurs what is behind a window, or
// behind a part of it, when the window asks; this lets our sheets ask.
#include <KWindowEffects>
#include <QPainterPath>
#include <QQmlEngine>
#include <QQmlExtensionPlugin>
#include <QRegion>
#include <QWindow>

class Glass : public QObject
{
    Q_OBJECT
public:
    using QObject::QObject;
    // The whole window, or a pane in it with round corners.
    Q_INVOKABLE void behind(QWindow *w, bool on, qreal x = 0, qreal y = 0, qreal width = 0, qreal height = 0, qreal round = 0)
    {
        if (!w)
            return;
        QRegion r;
        if (on && width > 0) {
            QPainterPath p;
            p.addRoundedRect(QRectF(x, y, width, height), round, round);
            r = QRegion(p.toFillPolygon().toPolygon());
        }
        KWindowEffects::enableBlurBehind(w, on, r);
    }
    Q_INVOKABLE bool can() const { return KWindowEffects::isEffectAvailable(KWindowEffects::BlurBehind); }
};

class GlassPlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri) override { qmlRegisterType<Glass>(uri, 1, 0, "Glass"); }
};
#include "glass.moc"
