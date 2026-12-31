"""做题方案的语义校验。

模型返回合法 JSON 不代表它给出了可画的图。这里先把常见的
退化方案拦下来，避免把空白图或坐标全重合的图交给 GeoGebra。
"""

from __future__ import annotations

import math


class PlanValidationError(ValueError):
    """方案不能形成可用的几何图形。"""


def _num(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _label(point):
    return str(point.get("label") or point.get("name") or "").strip()


def _point_xy(point):
    if "x" not in point and "y" not in point:
        return None
    x, y = _num(point.get("x")), _num(point.get("y"))
    if x is None or y is None:
        raise PlanValidationError("点坐标缺失或不是有限数字")
    return x, y


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def validate_plan(plan, dimension: str = "2D") -> None:
    if not isinstance(plan, dict):
        raise PlanValidationError("作图方案不是 JSON 对象")

    points = plan.get("points") or []
    funcs = plan.get("functions") or []
    if not points and not funcs:
        raise PlanValidationError("模型没有给出可画的点或函数")

    labels = {}
    coords = {}
    for point in points:
        if not isinstance(point, dict):
            raise PlanValidationError("points 中存在非对象项")
        label = _label(point)
        if not label:
            raise PlanValidationError("存在没有标签的点")
        if label in labels:
            raise PlanValidationError(f"点标签重复：{label}")
        labels[label] = point
        xy = _point_xy(point)
        if xy is None:
            continue
        z = _num(point.get("z", 0))
        if z is None:
            raise PlanValidationError(f"点 {label} 的 z 坐标不是有限数字")
        key = (round(xy[0], 6), round(xy[1], 6), round(z, 6) if str(dimension).upper() == "3D" else 0)
        if key in coords:
            raise PlanValidationError(f"点 {coords[key]} 和 {label} 坐标重合")
        coords[key] = label

    def endpoints(item):
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            return str(item[0]), str(item[1])
        if isinstance(item, dict):
            return str(item.get("a") or ""), str(item.get("b") or "")
        return "", ""

    for key in ("segments", "lines"):
        for item in plan.get(key) or []:
            a, b = endpoints(item)
            if not a or not b:
                raise PlanValidationError(f"{key} 中存在缺少端点的对象")
            if a not in labels or b not in labels:
                raise PlanValidationError(f"{key} 引用了不存在的点：{a} / {b}")
            pa, pb = _point_xy(labels[a]), _point_xy(labels[b])
            if pa is not None and pb is not None and _dist(pa, pb) < 1e-7:
                raise PlanValidationError(f"{key} {a}-{b} 长度为 0")

    for circle in plan.get("circles") or []:
        if not isinstance(circle, dict):
            raise PlanValidationError("circles 中存在非对象项")
        center = str(circle.get("center") or "")
        if not center:
            raise PlanValidationError("圆缺少圆心")
        if center not in labels:
            raise PlanValidationError(f"圆引用了不存在的圆心：{center}")
        if circle.get("radius") is not None:
            radius = _num(circle.get("radius"))
            if radius is None or radius <= 0:
                raise PlanValidationError(f"圆 {center} 的半径无效")
        elif circle.get("through") and str(circle.get("through")) not in labels:
            raise PlanValidationError(f"圆 {center} 引用了不存在的圆上点")

    for polygon in plan.get("polygons") or []:
        pts = polygon.get("points") or polygon.get("vertices") if isinstance(polygon, dict) else polygon
        if not isinstance(pts, (list, tuple)) or len(pts) < 3:
            raise PlanValidationError("多边形少于 3 个顶点")
        for name in pts:
            if str(name) not in labels:
                raise PlanValidationError(f"多边形引用了不存在的点：{name}")


def validate_scene(scene) -> None:
    if not scene.points and not scene.funcs:
        raise PlanValidationError("场景里没有可画的点或函数")

    seen = {}
    for point in scene.points:
        key = (round(point.x, 6), round(point.y, 6), round(getattr(point, "z", 0), 6))
        if key in seen:
            raise PlanValidationError(f"点 {seen[key]} 和 {point.label} 坐标重合")
        seen[key] = point.label

    for segment in getattr(scene, "segments", []):
        if not (scene.has(segment.a) and scene.has(segment.b)):
            raise PlanValidationError(f"线段 {segment.a}-{segment.b} 引用了不存在的点")
        a, b = scene.point(segment.a), scene.point(segment.b)
        if math.hypot(a.x - b.x, a.y - b.y) < 1e-7:
            raise PlanValidationError(f"线段 {segment.a}-{segment.b} 长度为 0")

    for circle in getattr(scene, "circles", []):
        if circle.radius is not None and circle.radius <= 1e-9:
            raise PlanValidationError(f"圆 {circle.center} 半径为 0")
