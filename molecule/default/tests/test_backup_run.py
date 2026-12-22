RESTIC_DIR = "/opt/restic"
LOG_DIR = f"{RESTIC_DIR}/log"

JOB_NAME = "test_ci"

SCRIPT_NAME = f"backup-{JOB_NAME}.sh"
SCRIPT_PATH = f"{RESTIC_DIR}/{SCRIPT_NAME}"

LOG_FILES = [
    f"{JOB_NAME}-backup-output.log",
    f"{JOB_NAME}-backup-result.log",
    f"{JOB_NAME}-forget-output.log",
    f"{JOB_NAME}-forget-result.log",
]



def test_backup_script_run_and_logs(host):

    cmd = host.run(f"bash {SCRIPT_PATH}")

    assert cmd.rc == 0, (
        f"Expected {SCRIPT_NAME} to succeed, but got rc={cmd.rc}\n"
        f"stdout:\n{cmd.stdout}\nstderr:\n{cmd.stderr}"
    )

    missing = []
    for log_name in LOG_FILES:
        log_path = f"{LOG_DIR}/{log_name}"
        f = host.file(log_path)
        assert f.exists, f"Expected log file {log_path} was not created"
        assert f.is_file, f"{log_path} exists but is not a regular file"
        assert f.size > 0, f"Log file {log_path} is empty"


    assert not missing, f"Expected log files were not created: {missing}"


def test_failed_pre_backup_command_aborts_backup(host):
    job_name = "test_pre_backup_failure"
    result = host.run("bash %s", f"{RESTIC_DIR}/backup-{job_name}.sh")

    observed = {
        "script_failed": result.rc != 0,
        "backup_ran": host.file(f"{LOG_DIR}/{job_name}-backup-result.log").exists,
        "monitoring_ran": host.file(f"{LOG_DIR}/{job_name}-monitoring").exists,
    }
    assert observed == {
        "script_failed": True,
        "backup_ran": False,
        "monitoring_ran": False,
    }, f"Exit code: {result.rc}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


def test_forget_paths_are_normalized_without_changing_backup_sources(host):
    script = host.file(f"{RESTIC_DIR}/backup-test_forget_path_normalization.sh")
    assert script.exists
    content = script.content_string

    assert "BACKUP_SOURCE='/opt/restic/// /'" in content
    assert "restic backup $BACKUP_SOURCE" in content
    assert "--path /opt/restic --path /" in content


def test_forget_path_is_normalized_for_scalar_source(host):
    script = host.file(SCRIPT_PATH)
    content = script.content_string

    assert "BACKUP_SOURCE=/opt/restic/" in content
    assert "forget --path /opt/restic" in content

