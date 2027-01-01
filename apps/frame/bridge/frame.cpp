// The frame of every window: one pane of glass with four round corners. KWin
// cuts the program itself to the same corners, which a theme made of pictures
// cannot ask for. Colours and measures come from ~/.config/sudosoc/frame, which
// sudosoc-theme writes.
#include <KDecoration3/DecoratedWindow>
#include <KDecoration3/Decoration>
#include <KDecoration3/DecorationButton>
#include <KDecoration3/DecorationButtonGroup>
#include <KDecoration3/DecorationSettings>
#include <KDecoration3/DecorationShadow>
#include <KPluginFactory>
#include <QPainter>
#include <QPainterPath>
#include <QSettings>
#include <QStandardPaths>
#include <QVariantAnimation>
#include <cmath>

using namespace KDecoration3;

struct Look {
    QColor bar, text, muted, rim, near, accent, line;
    qreal round, solid;
    int calm;
    static Look read()
    {
        QSettings s(QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/sudosoc/frame"), QSettings::IniFormat);
        auto c = [&](const char *k, const char *d) { return QColor(s.value(QLatin1String(k), QLatin1String(d)).toString()); };
        return {c("bar", "#0B0D12"), c("text", "#F4F1EA"), c("muted", "#9AA0A8"), c("rim", "#3A3F47"), c("near", "#2A2E35"), c("accent", "#8B0000"), c("line", "#C8102E"),
                s.value(QStringLiteral("round"), 20).toReal(), s.value(QStringLiteral("solid"), .88).toReal(), s.value(QStringLiteral("quick"), 120).toInt()};
    }
};

class Frame;

class Button : public DecorationButton
{
    Q_OBJECT
public:
    Button(DecorationButtonType type, Decoration *frame, QObject *parent);
    explicit Button(QObject *parent, const QVariantList &args) : Button(args.at(0).value<DecorationButtonType>(), args.at(1).value<Decoration *>(), parent) { }
    void paint(QPainter *p, const QRectF &area) override;

private:
    qreal m_near = 0;
    QVariantAnimation m_move;
};

class Frame : public Decoration
{
    Q_OBJECT
public:
    explicit Frame(QObject *parent = nullptr, const QVariantList &args = {}) : Decoration(parent, args) { }
    bool init() override;
    void paint(QPainter *p, const QRectF &area) override;
    const Look &look() const { return m_look; }
    bool full() const { return window()->isMaximized(); }

private:
    void again();
    void measure();
    void place();
    void shade();
    qreal corner() const { return full() || window()->isMaximizedVertically() || window()->isMaximizedHorizontally() ? 0 : m_look.round; }
    Look m_look;
    DecorationButtonGroup *m_left = nullptr, *m_right = nullptr;
};

Button::Button(DecorationButtonType type, Decoration *frame, QObject *parent) : DecorationButton(type, frame, parent)
{
    setGeometry(QRectF(0, 0, 24, 24));
    m_move.setDuration(static_cast<Frame *>(frame)->look().calm);
    connect(&m_move, &QVariantAnimation::valueChanged, this, [this](const QVariant &v) { m_near = v.toReal(); update(); });
    connect(this, &DecorationButton::hoveredChanged, this, [this](bool on) {
        m_move.stop();
        m_move.setStartValue(m_near);
        m_move.setEndValue(on ? 1. : 0.);
        m_move.start();
    });
    auto *w = frame->window();
    if (type == DecorationButtonType::Menu)
        connect(w, &DecoratedWindow::iconChanged, this, [this] { update(); });
}

static QColor mix(const QColor &a, const QColor &b, qreal t)
{
    return QColor::fromRgbF(a.redF() + (b.redF() - a.redF()) * t, a.greenF() + (b.greenF() - a.greenF()) * t, a.blueF() + (b.blueF() - a.blueF()) * t, a.alphaF() + (b.alphaF() - a.alphaF()) * t);
}

void Button::paint(QPainter *p, const QRectF &area)
{
    if (!geometry().intersects(area))
        return;
    const auto *f = static_cast<Frame *>(decoration());
    const Look &k = f->look();
    const bool active = f->window()->isActive();
    const QRectF g = geometry();
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    if (type() == DecorationButtonType::Menu) {
        f->window()->icon().paint(p, QRectF(g.center().x() - 9, g.center().y() - 9, 18, 18).toRect());
        p->restore();
        return;
    }
    QColor ground = k.text, edge = k.text, ink = active ? k.text : k.muted;
    ground.setAlphaF(.07 + .09 * m_near);
    edge.setAlphaF(.14 + .14 * m_near);
    if (type() == DecorationButtonType::Close) {
        // Red is here all the time, as it is for everything that is on.
        ground = mix(active ? k.accent : ground, k.line, m_near);
        edge = mix(active ? k.line : edge, k.line, m_near);
        if (active || m_near > .5)
            ink = Qt::white;
    } else if (isChecked() && type() != DecorationButtonType::Maximize) {
        ground = k.accent;
        edge = k.line;
        ink = Qt::white;
    }
    const qreal r = 11 - (isPressed() ? 1 : 0);
    const QPointF c = g.center();
    p->setPen(QPen(edge, 1));
    p->setBrush(ground);
    p->drawEllipse(c, r - .5, r - .5);
    p->setBrush(Qt::NoBrush);
    p->setPen(QPen(ink, 1.5, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    p->translate(c);
    switch (type()) {
    case DecorationButtonType::Close:
        p->drawLine(QPointF(-3.5, -3.5), QPointF(3.5, 3.5));
        p->drawLine(QPointF(3.5, -3.5), QPointF(-3.5, 3.5));
        break;
    case DecorationButtonType::Minimize:
        p->drawLine(QPointF(-4, 0), QPointF(4, 0));
        break;
    case DecorationButtonType::Maximize:
        if (isChecked()) {
            p->drawRoundedRect(QRectF(-4, -1.8, 5.8, 5.8), 1.2, 1.2);
            p->drawPolyline(QPolygonF({QPointF(-1.6, -4), QPointF(4, -4), QPointF(4, 1.6)}));
        } else
            p->drawRoundedRect(QRectF(-3.8, -3.8, 7.6, 7.6), 1.8, 1.8);
        break;
    case DecorationButtonType::KeepAbove:
        p->drawPolyline(QPolygonF({QPointF(-3.6, 1.6), QPointF(0, -2), QPointF(3.6, 1.6)}));
        break;
    case DecorationButtonType::KeepBelow:
        p->drawPolyline(QPolygonF({QPointF(-3.6, -1.6), QPointF(0, 2), QPointF(3.6, -1.6)}));
        break;
    case DecorationButtonType::OnAllDesktops:
        p->setBrush(ink);
        p->drawEllipse(QPointF(0, 0), 2.2, 2.2);
        break;
    case DecorationButtonType::ContextHelp:
        p->drawLine(QPointF(0, -4), QPointF(0, 1));
        p->drawPoint(QPointF(0, 4));
        break;
    default:
        p->drawLine(QPointF(-3.5, -1.5), QPointF(3.5, -1.5));
        p->drawLine(QPointF(-3.5, 1.5), QPointF(3.5, 1.5));
    }
    p->restore();
}

bool Frame::init()
{
    m_look = Look::read();
    auto make = [](DecorationButtonType t, Decoration *d, QObject *o) -> DecorationButton * { return new Button(t, d, o); };
    m_left = new DecorationButtonGroup(DecorationButtonGroup::Position::Left, this, make);
    m_right = new DecorationButtonGroup(DecorationButtonGroup::Position::Right, this, make);
    m_left->setSpacing(8);
    m_right->setSpacing(8);
    auto *w = window();
    connect(settings().get(), &DecorationSettings::reconfigured, this, &Frame::again);
    connect(w, &DecoratedWindow::activeChanged, this, [this] { shade(); update(); });
    connect(w, &DecoratedWindow::captionChanged, this, [this] { update(titleBar()); });
    connect(w, &DecoratedWindow::maximizedChanged, this, &Frame::measure);
    connect(w, &DecoratedWindow::maximizedVerticallyChanged, this, &Frame::measure);
    connect(w, &DecoratedWindow::maximizedHorizontallyChanged, this, &Frame::measure);
    connect(w, &DecoratedWindow::shadedChanged, this, &Frame::measure);
    connect(w, &DecoratedWindow::sizeChanged, this, &Frame::place);
    connect(w, &DecoratedWindow::nextScaleChanged, this, &Frame::measure);
    setOpaque(false);
    measure();
    shade();
    return true;
}

void Frame::again()
{
    m_look = Look::read();
    measure();
    shade();
    update();
}

void Frame::measure()
{
    const qreal r = corner();
    setBorders(QMarginsF(0, 40, 0, 0));
    setBorderRadius(BorderRadius(r));
    setBorderOutline(r > 0 ? BorderOutline(1, m_look.rim, BorderRadius(r)) : BorderOutline());
    setResizeOnlyBorders(full() ? QMarginsF() : QMarginsF(8, 0, 8, 8));
    place();
    update();
}

void Frame::place()
{
    setTitleBar(QRectF(0, 0, size().width(), 40));
    m_left->setPos(QPointF(14, 8));
    m_right->setPos(QPointF(size().width() - 14 - m_right->geometry().width(), 8));
    QPainterPath p;
    const qreal r = corner();
    p.addRoundedRect(QRectF(0, 0, size().width(), 40 + r), r, r);
    setBlurRegion(QRegion(p.toFillPolygon().toPolygon()) & QRect(0, 0, int(std::ceil(size().width())), 40));
}

void Frame::shade()
{
    // Drawn once for each look and kept: every window has the same one.
    static std::shared_ptr<DecorationShadow> kept[2];
    static qreal at = -1;
    const bool day = m_look.bar.lightnessF() > .5;
    if (at != m_look.round + (day ? 1000 : 0)) {
        kept[0].reset();
        kept[1].reset();
        at = m_look.round + (day ? 1000 : 0);
    }
    const bool on = window()->isActive();
    auto &s = kept[on];
    if (!s) {
        const int pad = 36, mid = int(m_look.round) + 12, n = 2 * (pad + mid) + 1;
        QImage i(n, n, QImage::Format_ARGB32_Premultiplied);
        const qreal r = m_look.round, half = n / 2. - pad;
        for (int y = 0; y < n; ++y)
            for (int x = 0; x < n; ++x) {
                // How far from a round box that lies a little lower.
                const qreal qx = std::abs(x + .5 - n / 2.) - half + r, qy = std::abs(y + .5 - n / 2. - 6) - half + r;
                const qreal d = std::hypot(std::max(qx, 0.), std::max(qy, 0.)) + std::min(std::max(qx, qy), 0.) - r;
                const qreal t = std::clamp(1 - d / (pad - 6), 0., 1.);
                i.setPixelColor(x, y, QColor(0, 0, 0, int(255 * (on ? .42 : .24) * (day ? .5 : 1) * t * t)));
            }
        QPainter p(&i);
        p.setRenderHint(QPainter::Antialiasing);
        p.setCompositionMode(QPainter::CompositionMode_DestinationOut);
        p.setPen(Qt::NoPen);
        p.setBrush(Qt::black);
        p.drawRoundedRect(QRectF(pad, pad, n - 2 * pad, n - 2 * pad), r, r);
        p.end();
        s = std::make_shared<DecorationShadow>();
        s->setPadding(QMarginsF(pad, pad, pad, pad));
        s->setInnerShadowRect(QRectF(n / 2, n / 2, 1, 1));
        s->setShadow(i);
    }
    setShadow(s);
}

void Frame::paint(QPainter *p, const QRectF &area)
{
    const QRectF bar(0, 0, size().width(), window()->isShaded() ? size().height() : 40);
    const qreal r = corner();
    const bool on = window()->isActive();
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    p->setClipRect(bar);
    QColor c = m_look.bar;
    c.setAlphaF(full() ? 1 : m_look.solid);
    p->setPen(Qt::NoPen);
    p->setBrush(c);
    p->drawRoundedRect(QRectF(0, 0, bar.width(), bar.height() + (window()->isShaded() ? 0 : r)), r, r);
    // light from above
    if (r > 0) {
        QLinearGradient g(0, 0, bar.width(), 0);
        g.setColorAt(0, Qt::transparent);
        g.setColorAt(.5, QColor(255, 255, 255, on ? 46 : 22));
        g.setColorAt(1, Qt::transparent);
        p->fillRect(QRectF(r, 0, bar.width() - 2 * r, 1), g);
    }
    // the title stands in the middle of the window, or where there is room
    const qreal from = m_left->geometry().right() + 12, to = m_right->geometry().left() - 12;
    p->setFont(settings()->font());
    const QFontMetricsF m(p->font());
    const QString t = m.elidedText(window()->caption(), Qt::ElideMiddle, std::max(0., to - from));
    const qreal w = m.horizontalAdvance(t) + 1, x = std::clamp((bar.width() - w) / 2, from, std::max(from, to - w));
    p->setPen(on ? m_look.text : m_look.muted);
    p->drawText(QRectF(x, 0, w, 40), Qt::AlignVCenter | Qt::AlignLeft | Qt::TextSingleLine, t);
    p->restore();
    m_left->paint(p, area);
    m_right->paint(p, area);
}

K_PLUGIN_FACTORY_WITH_JSON(FrameFactory, "frame.json", registerPlugin<Frame>(); registerPlugin<Button>();)

#include "frame.moc"
