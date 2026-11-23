#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright (c) 2026 Busana Apparel Group. All rights reserved.
#
# This product and it's source code is protected by patents, copyright laws and
# international copyright treaties, as well as other intellectual property
# laws and treaties. The product is licensed, not sold.
#
# The source code and sample programs in this package or parts hereof
# as well as the documentation shall not be copied, modified or redistributed
# without permission, explicit or implied, of the author.
#
# This module is part of Artanis Enterprise Platform and is released under
# the Apache-2.0 License: https://www.apache.org/licenses/LICENSE-2.0
import logging
import typing as t

from artanis import exceptions
from artanis._core.route_table import Resolution, RouteTable
from artanis.asgi import types, url
from artanis.asgi.http import APIErrorResponse
from artanis.asgi.lifespan import Lifespan
from artanis.asgi.routing.routes.base import BaseRoute, ResolveResult, ResolveType
from artanis.asgi.routing.routes.http import Route
from artanis.asgi.routing.routes.mount import Mount
from artanis.asgi.routing.routes.websocket import WebSocketRoute
from artanis.injection import Component, Components

if t.TYPE_CHECKING:
    from artanis.asgi.asgibase import BaseASGIService
    from artanis.asgi.auth.validator import AccessValidator

__all__ = ["Router"]

logger = logging.getLogger(__name__)


def _parse_resolve_result(raw: t.Any) -> ResolveResult | None:
    if raw is None:
        return None
    if raw[0] == Resolution.MethodNotAllowed:
        return ResolveResult(type=ResolveType.method_not_allowed, index=raw[1], allowed_methods=tuple(raw[2]))
    return ResolveResult(
        type=ResolveType.mount if raw[0] == Resolution.Mount else ResolveType.full,
        index=raw[1],
        params=tuple(raw[2]),
        matched=raw[3],
        unmatched=raw[4],
    )


class Router:
    def __init__(
            self,
            routes: t.Sequence[BaseRoute] | None = None,
            *,
            app: "BaseASGIService",
            components: t.Sequence["Component"] | set["Component"] | None = None,
            lifespan: t.Callable[["BaseASGIService | None"], t.AsyncContextManager] | None = None,
    ):
        """A router for containing all routes and mount points.

        :param routes: Routes part of this router.
        :param components: Components registered in this router.
        :param lifespan: Lifespan function.
        :param root: ASGIService application.
        """
        self.app = app
        self.routes: list[BaseRoute] = [] if routes is None else list(routes)
        self.components = Components(components if components else set())
        self.lifespan = Lifespan(lifespan)
        self._route_table = RouteTable()

        for route in self.routes:
            route._build(self.app)

    def __hash__(self) -> int:
        return hash(tuple(self.routes))

    def __eq__(self, other: t.Any) -> bool:
        return isinstance(other, Router) and self.routes == other.routes

    async def __call__(self, scope: types.Scope, receive: types.Receive, send: types.Send) -> None:
        logger.debug("Request: %s", str(scope))
        if scope["type"] not in ("http", "websocket", "lifespan"):
            raise ValueError(f"Wrong scope type ({scope['type']})")

        if scope["type"] == "lifespan":
            await self.lifespan(scope, receive, send)
            return

        if "router" not in scope:
            scope["router"] = self

        route, route_scope = self.resolve_route(scope)
        try:
            validator: AccessValidator = route_scope.get('access_validator', None)
            if validator:
                required_permissions = set(route.tags.get("permissions", []))
                await validator.validate(route_scope, required_permissions)
        except exceptions.HTTPException as exc:
            route = APIErrorResponse(
                status_code=exc.status_code,
                detail=exc.detail,
                headers=exc.headers,
            )
        await route(route_scope, receive, send)

    def add_component(self, component: Component):
        """Register a new component.

        :param component: Component to register.
        """
        self.components = Components(self.components + (component,))

    def add_component_set(self, components: t.Sequence[Component] | set[Component] | None = None):
        self.components = Components([*self.components, *(components or [])])

    def add_route(
            self,
            path: str | None = None,
            endpoint: types.HTTPHandler | None = None,
            methods: list[str] | None = None,
            *,
            name: str | None = None,
            include_in_schema: bool = True,
            route: Route | None = None,
            pagination: types.Pagination | None = None,
            tags: dict[str, t.Any] | None = None,
    ) -> Route:
        """Register a new HTTP route in this router under given path.

        :param path: URL path.
        :param endpoint: HTTP endpoint.
        :param methods: List of valid HTTP methods (only applies for routes).
        :param name: Endpoint or route name.
        :param include_in_schema: True if this route or endpoint should be declared as part of the API schema.
        :param route: HTTP route.
        :param pagination: Apply a pagination technique.
        :param tags: Tags to add to the route or endpoint.
        :return: Route.
        """
        if path is not None and endpoint is not None:
            route = Route(
                path,
                endpoint=endpoint,
                methods=methods,
                name=name,
                include_in_schema=include_in_schema,
                pagination=pagination,
                tags=tags,
            )

        if route is None:
            raise exceptions.ApplicationError("Either 'path' and 'endpoint', or 'route' variables are needed")

        self.routes.append(route)
        route._build(self.app)
        return route

    def route(
            self,
            path: str,
            methods: list[str] | None = None,
            *,
            name: str | None = None,
            include_in_schema: bool = True,
            pagination: types.Pagination | None = None,
            tags: dict[str, t.Any] | None = None,
    ) -> t.Callable[[types.HTTPHandler], types.HTTPHandler]:
        """Decorator version for registering a new HTTP route in this router under given path.

        :param path: URL path.
        :param methods: List of valid HTTP methods (only applies for routes).
        :param name: Endpoint or route name.
        :param include_in_schema: True if this route or endpoint should be declared as part of the API schema.
        :param pagination: Apply a pagination technique.
        :param tags: Tags to add to the endpoint.
        :return: Decorated route.
        """

        def decorator(func: types.HTTPHandler) -> types.HTTPHandler:
            self.add_route(
                path,
                func,
                methods=methods,
                name=name,
                include_in_schema=include_in_schema,
                pagination=pagination,
                tags=tags,
            )
            return func

        return decorator

    def add_websocket_route(
            self,
            path: str | None = None,
            endpoint: types.WebSocketHandler | None = None,
            *,
            name: str | None = None,
            route: WebSocketRoute | None = None,
            pagination: types.Pagination | None = None,
            tags: dict[str, t.Any] | None = None,
    ) -> WebSocketRoute:
        """Register a new websocket route in this router under given path.

        :param path: URL path.
        :param endpoint: Websocket function or endpoint.
        :param name: Websocket route name.
        :param route: Specific route class.
        :param pagination: Apply a pagination technique.
        :param tags: Tags to add to the websocket route.
        :return: Websocket route.
        """
        if path is not None and endpoint is not None:
            route = WebSocketRoute(path, endpoint=endpoint, name=name, pagination=pagination, tags=tags)

        if route is None:
            raise exceptions.ApplicationError("Either 'path' and 'endpoint', or 'route' variables are needed")

        self.routes.append(route)
        route._build(self.app)
        return route

    def websocket_route(
            self,
            path: str,
            *,
            name: str | None = None,
            pagination: types.Pagination | None = None,
            tags: dict[str, t.Any] | None = None,
    ) -> t.Callable[[types.WebSocketHandler], types.WebSocketHandler]:
        """Decorator version for registering a new websocket route in this router under given path.

        :param path: URL path.
        :param name: Websocket route name.
        :param pagination: Apply a pagination technique.
        :param tags: Tags to add to the websocket route.
        :return: Decorated websocket route.
        """

        def decorator(func: types.WebSocketHandler) -> types.WebSocketHandler:
            self.add_websocket_route(path, func, name=name, pagination=pagination, tags=tags)
            return func

        return decorator

    def mount(
            self,
            path: str | None = None,
            app: types.App | None = None,
            *,
            name: str | None = None,
            mount: Mount | None = None,
            tags: dict[str, t.Any] | None = None,
    ) -> Mount:
        """Register a new mount point containing an ASGI app in this router under given path.

        :param path: URL path.
        :param app: ASGI app to mount.
        :param name: Route name.
        :param mount: Mount.
        :param tags: Tags to add to the mount.
        :return: Mount.
        """
        if path is not None and app is not None:
            mount = Mount(path, app=app, name=name, tags=tags)

        if mount is None:
            raise exceptions.ApplicationError("Either 'path' and 'app', or 'mount' variables are needed")

        self.routes.append(mount)
        mount._build(self.app)
        return mount

    def resolve_route(self, scope: types.Scope) -> tuple[BaseRoute, types.Scope]:
        """Look for a route that matches given ASGI scope.

        :param scope: ASGI scope.
        :raise MethodNotAllowedException: If route is resolved but http method is not valid.
        :raise NotFoundException: If route cannot be resolved.
        :return: Route and its scope.
        """

        partial = None
        partial_allowed_methods: set[str] = set()

        for route in self.routes:
            m = route.match(scope)
            if m == route.Match.full:
                route_scope = types.Scope({**scope, **route.route_scope(scope)})

                if isinstance(route, Mount):
                    try:
                        return route.app.resolve_route(route_scope)  # type: ignore[no-any-return,union-attr]
                    except AttributeError:
                        ...

                return route, route_scope
            elif m == route.Match.partial:
                partial = route
                if isinstance(route, Route):
                    partial_allowed_methods |= route.methods

        if partial:
            route_scope = types.Scope({**scope, **partial.route_scope(scope)})
            raise exceptions.MethodNotAllowedException(
                route_scope.get("root_path", "") + route_scope["path"], route_scope["method"], partial_allowed_methods
            )

        raise exceptions.NotFoundException(
            path=scope.get("root_path", "") + scope["path"], params=scope.get("path_params")
        )

    def resolve_url(self, name: str, **path_params: t.Any) -> url.URL:
        """Look for a route URL given the route name and path params.

        :param name: Route name.
        :param path_params: Path params.
        :return: Route URL.
        """
        for route in self.routes:
            try:
                return route.resolve_url(name, **path_params)
            except exceptions.NotFoundException:
                pass
        raise exceptions.NotFoundException(params=path_params, name=name)
