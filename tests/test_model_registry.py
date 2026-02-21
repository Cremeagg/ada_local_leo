import config


def test_default_profile_in_registry():
    assert config.DEFAULT_MODEL_PROFILE in config.MODEL_REGISTRY


def test_responder_model_derives_from_default():
    default_profile = config.DEFAULT_MODEL_PROFILE
    assert config.RESPONDER_MODEL == config.MODEL_REGISTRY[default_profile]["model"]
