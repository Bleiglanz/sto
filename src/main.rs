use spec_starter::{app, bind_addr};

/// @relation(SRD-002, scope=function)
#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let addr = bind_addr(std::env::var("BIND_ADDR").ok().as_deref())?;
    let listener = tokio::net::TcpListener::bind(addr).await?;
    println!("listening on {addr}");
    axum::serve(listener, app()).await?;
    Ok(())
}
