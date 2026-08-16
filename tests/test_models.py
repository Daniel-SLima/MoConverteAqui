from moconverte.models import Operation, QualityProfile, JobOptions


def test_job_options_defaults_to_recommended_profile():
    options = JobOptions(operation=Operation.COMPRESS_IMAGE)
    assert options.profile is QualityProfile.RECOMMENDED
    assert options.manual_quality is None
