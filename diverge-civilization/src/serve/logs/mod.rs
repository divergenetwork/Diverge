//! The requests over the logs, served: [`list`], a log read and perhaps
//! watched, and [`accounts`], the logs of accounts deleted. What more
//! than one of them fails with is a [`Failure`].

mod failure;

pub use failure::*;

pub mod accounts;
pub mod list;
