//! The one PostgreSQL this program may be built with.
//!
//! `postgresql_embedded` bakes a PostgreSQL archive into this program
//! as it is compiled, and which one is the build's
//! `POSTGRESQL_VERSION`: unset, the newest upstream has published on
//! the day. A cluster is opened only by the major version that made
//! it, so two builds that bake in different majors make clusters the
//! other cannot open — and a build from source did, for as long as
//! only the release workflow set the variable.
//!
//! The rules:
//!
//! 1. **One version, stated here.** [`PINNED`] is it.
//! 2. **No other builds.** A build whose `POSTGRESQL_VERSION` is not
//!    exactly `=<PINNED>` fails, saying so: unset, or set to anything
//!    else. The workspace's `.cargo/config.toml` sets it for every
//!    build made in the workspace, and the release workflow sets it
//!    for the tags it builds.
//! 3. **The program knows what it carries.** The version is handed to
//!    the crate as `DIVERGE_POSTGRESQL_VERSION`, which the program
//!    checks the archive it finds baked in against, and every cluster
//!    it is asked to open.
//! 4. **Moved on purpose.** Changing [`PINNED`] within a major version
//!    is a commit that changes it here, in `.cargo/config.toml` and in
//!    the release workflow. Changing its major is that and a way for
//!    every cluster already made to follow, which this program does
//!    not have: until it does, the major does not move.
//! 5. **A changed pin wants its archive fetched again.** The archive
//!    is fetched and baked in by `postgresql_embedded`'s own build,
//!    which a build directory keeps and does not make again because
//!    the variable changed. A build directory that baked another
//!    version in before keeps it, and the program built from it
//!    carries that one: it says so when it starts, and starts nothing
//!    (`install::Error::Baked`). `cargo clean -p postgresql_embedded
//!    -p postgresql_archive` has the next build fetch the pinned one.

/// Rule 1.
const PINNED: &str = "18.7.0";

fn main() {
    println!("cargo:rerun-if-env-changed=POSTGRESQL_VERSION");
    println!("cargo:rerun-if-changed=build.rs");
    // Rule 2.
    let wanted = format!("={PINNED}");
    match std::env::var("POSTGRESQL_VERSION") {
        Ok(given) if given == wanted => {}
        Ok(given) => panic!(
            "diverge-postgres is built with PostgreSQL {PINNED} and no other: POSTGRESQL_VERSION is `{given}`, and must be `{wanted}`. See diverge-postgres/build.rs."
        ),
        Err(_) => panic!(
            "diverge-postgres is built with PostgreSQL {PINNED} and no other: POSTGRESQL_VERSION is not set, and must be `{wanted}`. The workspace's .cargo/config.toml sets it; a build from outside the workspace sets it itself. See diverge-postgres/build.rs."
        ),
    }
    // Rule 3.
    println!("cargo:rustc-env=DIVERGE_POSTGRESQL_VERSION={PINNED}");
}
