import os
import sys

import click
import click.testing
import pytest


def test_r1_record_output_chunks_omitted_or_false_is_empty_tuple():
    @click.command()
    def cli():
        click.echo("out")
        click.echo("err", err=True)

    result = click.testing.CliRunner().invoke(cli)
    assert result.exit_code == 0
    chunks = result.output_chunks
    assert isinstance(chunks, tuple)
    assert chunks == ()

    with pytest.raises(AttributeError):
        result.output_chunks = ()

    result = click.testing.CliRunner(record_output_chunks=False).invoke(cli)
    assert result.exit_code == 0
    assert result.output_chunks == ()


def test_r1_record_output_chunks_is_keyword_only():
    runner = click.testing.CliRunner("utf-8", None, False, True, "sys")
    assert runner.charset == "utf-8"
    assert runner.capture == "sys"

    with pytest.raises(TypeError):
        click.testing.CliRunner("utf-8", None, False, True, "sys", True)

    @click.command()
    def cli():
        click.echo("recorded")

    result = click.testing.CliRunner(record_output_chunks=True).invoke(cli)
    assert result.exit_code == 0
    assert isinstance(result.output_chunks, tuple)
    assert result.output_chunks
    assert {chunk.stream for chunk in result.output_chunks} == {"stdout"}


def test_r2_chunks_tag_streams_and_preserve_write_order():
    @click.command()
    def cli():
        sys.stdout.buffer.write(b"out-1\n")
        sys.stderr.buffer.write(b"err-1\n")
        sys.stdout.buffer.write(b"out-2")
        sys.stderr.buffer.write(b"err-2")

    result = click.testing.CliRunner(record_output_chunks=True).invoke(cli)
    assert result.exit_code == 0
    chunks = result.output_chunks

    assert isinstance(chunks, tuple)
    assert [(chunk.stream, chunk.data) for chunk in chunks] == [
        ("stdout", b"out-1\n"),
        ("stderr", b"err-1\n"),
        ("stdout", b"out-2"),
        ("stderr", b"err-2"),
    ]
    assert all(isinstance(chunk, click.testing.OutputChunk) for chunk in chunks)
    assert all(isinstance(chunk.data, bytes) for chunk in chunks)
    assert result.output_bytes == b"out-1\nerr-1\nout-2err-2"
    assert b"".join(chunk.data for chunk in chunks) == result.output_bytes

    with pytest.raises(AttributeError):
        chunks[0].data = b"changed"


def test_r3_chunk_bytes_are_exact_and_not_normalized():
    stdout_data = b"out\r\nline\xff\x00"
    stderr_data = b"err\rline\n\x80"

    @click.command()
    def cli():
        sys.stdout.buffer.write(stdout_data)
        sys.stderr.buffer.write(stderr_data)

    result = click.testing.CliRunner(record_output_chunks=True).invoke(cli)
    assert result.exit_code == 0
    chunks = result.output_chunks

    stdout_chunks = tuple(chunk for chunk in chunks if chunk.stream == "stdout")
    stderr_chunks = tuple(chunk for chunk in chunks if chunk.stream == "stderr")

    assert b"".join(chunk.data for chunk in stdout_chunks) == result.stdout_bytes
    assert b"".join(chunk.data for chunk in stderr_chunks) == result.stderr_bytes
    assert result.stdout_bytes == stdout_data
    assert result.stderr_bytes == stderr_data
    assert result.output_bytes == stdout_data + stderr_data
    assert stdout_chunks[0].data == stdout_data
    assert stderr_chunks[0].data == stderr_data
    assert stdout_chunks[0].data != stdout_data.replace(b"\r\n", b"\n")


@pytest.mark.skipif(sys.platform == "win32", reason="fd capture is unavailable on Windows")
def test_r4_fd_capture_records_recovered_bytes():
    @click.command()
    def cli():
        os.write(1, b"fd-out")
        os.write(2, b"fd-err")

    result = click.testing.CliRunner(
        capture="fd", record_output_chunks=True
    ).invoke(cli)
    assert result.exit_code == 0
    chunks = result.output_chunks

    assert [(chunk.stream, chunk.data) for chunk in chunks] == [
        ("stdout", b"fd-out"),
        ("stderr", b"fd-err"),
    ]
    assert result.stdout_bytes == b"fd-out"
    assert result.stderr_bytes == b"fd-err"
    assert result.output_bytes == b"fd-outfd-err"
    assert (
        b"".join(chunk.data for chunk in chunks if chunk.stream == "stdout")
        == result.stdout_bytes
    )
    assert (
        b"".join(chunk.data for chunk in chunks if chunk.stream == "stderr")
        == result.stderr_bytes
    )


@pytest.mark.skipif(sys.platform == "win32", reason="fd capture is unavailable on Windows")
def test_r4_fd_capture_appends_recovered_bytes_as_trailing_chunks():
    @click.command()
    def cli():
        os.write(1, b"fd-out")
        os.write(2, b"fd-err")
        sys.stdout.buffer.write(b"py-out")
        sys.stderr.buffer.write(b"py-err")

    result = click.testing.CliRunner(
        capture="fd", record_output_chunks=True
    ).invoke(cli)
    assert result.exit_code == 0
    chunks = result.output_chunks

    assert [(chunk.stream, chunk.data) for chunk in chunks] == [
        ("stdout", b"py-out"),
        ("stderr", b"py-err"),
        ("stdout", b"fd-out"),
        ("stderr", b"fd-err"),
    ]
    assert result.stdout_bytes == b"py-outfd-out"
    assert result.stderr_bytes == b"py-errfd-err"
    assert result.output_bytes == b"py-outpy-errfd-outfd-err"


def test_r5_default_result_bytes_text_and_order_unchanged():
    @click.command()
    def cli():
        sys.stdout.write("out-1")
        sys.stdout.flush()
        sys.stderr.write("err-1")
        sys.stderr.flush()
        sys.stdout.buffer.write(b"out-2\r\n")
        sys.stderr.buffer.write(b"err-2\r\n")

    runner = click.testing.CliRunner()
    assert runner.capture == "sys"
    result = runner.invoke(cli)

    assert result.exit_code == 0
    assert result.stdout_bytes == b"out-1out-2\r\n"
    assert result.stderr_bytes == b"err-1err-2\r\n"
    assert result.output_bytes == b"out-1err-1out-2\r\nerr-2\r\n"
    assert result.stdout == "out-1out-2\n"
    assert result.stderr == "err-1err-2\n"
    assert result.output == "out-1err-1out-2\nerr-2\n"


def test_r5_capture_validation_unchanged():
    with pytest.raises(ValueError):
        click.testing.CliRunner(capture="invalid")

    if sys.platform == "win32":
        with pytest.raises(ValueError):
            click.testing.CliRunner(capture="fd")
    else:
        assert click.testing.CliRunner(capture="fd").capture == "fd"
