"""Export an interactive route snapshot with all plotting assets embedded locally."""

import plotly.graph_objects as go


def export_map(city, order, filename):
    fig = go.Figure()
    for r in city.roads:
        nodes = [city.nodes[key] for key in (r.from_id, r.to_id)]
        fig.add_scatter(
            x=[n.x_km for n in nodes],
            y=[n.y_km for n in nodes],
            mode="lines",
            showlegend=False,
            line=dict(
                width=4, color="#bd7766" if r.traffic_multiplier > 1 else "#586a78"
            ),
            text=f"{r.from_id} ↔ {r.to_id} · {r.travel_minutes:g} min",
            hovertemplate="%{text}<extra></extra>",
        )
    for name, path, color in [
        ("Driver to pickup", order["pickup_path"], "#72e7b9"),
        ("Delivery route", order["delivery_path"], "#ffc15b"),
    ]:
        nodes = [city.nodes[key] for key in path]
        fig.add_scatter(
            name=name,
            x=[n.x_km for n in nodes],
            y=[n.y_km for n in nodes],
            text=path,
            mode="lines+markers",
            line=dict(color=color, width=5),
        )
    if order["position"] is not None:
        x, y = order["position"]
        fig.add_scatter(
            name=order["driver"],
            x=[x],
            y=[y],
            mode="markers",
            marker=dict(symbol="square", size=14, color="white"),
        )
    fig.update_layout(
        template="plotly_dark",
        title=f"RouteDispatch · Order {order['id']} · Minute {order['minute']:g}",
        xaxis_title="East (km)",
        yaxis_title="South (km)",
        dragmode="pan",
    )
    fig.update_yaxes(autorange="reversed", scaleanchor="x", scaleratio=1)
    fig.write_html(
        str(filename),
        include_plotlyjs=True,
        auto_open=False,
        config={"scrollZoom": True},
    )
