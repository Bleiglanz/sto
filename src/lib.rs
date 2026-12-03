//! Walking skeleton. Every item that implements a requirement carries a
//! relation marker directly above it (see `.claude/rules/code.md`).

use std::net::SocketAddr;

use axum::{http::StatusCode, routing::get, Router};

pub const DEFAULT_BIND_ADDR: &str = "127.0.0.1:3000";

/// Builds the application router.
pub fn app() -> Router {
    Router::new().route("/health", get(health))
}

/// @relation(SRD-001, scope=function)
async fn health() -> StatusCode {
    StatusCode::OK
}

/// Resolves the listen address from the value of `BIND_ADDR`, if any.
///
/// Takes the value as an argument so that tests do not touch the process
/// environment.
/// @relation(SRD-002, SRD-003, scope=function)
pub fn bind_addr(value: Option<&str>) -> Result<SocketAddr, std::net::AddrParseError> {
    value.unwrap_or(DEFAULT_BIND_ADDR).parse()
}
