//! One test function per acceptance criterion. The marker links the test to
//! its requirement; `tools/spec.py progress` matches the function name
//! against the test runner output.

use axum::{
    body::Body,
    http::{Request, StatusCode},
};
use spec_starter::{app, bind_addr};
use tower::ServiceExt;

/// @relation(SRD-001, scope=function)
#[tokio::test]
async fn srd_001_health_returns_200() {
    let response = app()
        .oneshot(
            Request::builder()
                .uri("/health")
                .body(Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK);
}

/// @relation(SRD-002, scope=function)
#[test]
fn srd_002_bind_addr_from_environment_value() {
    let addr = bind_addr(Some("127.0.0.1:4000")).unwrap();
    assert_eq!(addr.to_string(), "127.0.0.1:4000");
}

/// @relation(SRD-003, scope=function)
#[test]
fn srd_003_bind_addr_default() {
    let addr = bind_addr(None).unwrap();
    assert_eq!(addr.to_string(), "127.0.0.1:3000");
}
