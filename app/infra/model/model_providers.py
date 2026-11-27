from app.shared.model import get_llm_client


class ModelProvider:
    # 1.获取大语言模型
    def llm_model(self, model_name: str | None = None, json_mode: bool = False):
        return get_llm_client(model=model_name, json_mode=json_mode)

    # 2.获取视觉模型
    def vision_model(self, model_name: str | None = None, ):
        return get_llm_client(model=model_name)


model_provider = ModelProvider()
