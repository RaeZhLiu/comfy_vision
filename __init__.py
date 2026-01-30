from .nodes import VolcengineSubmitTask, VolcengineQueryTask

NODE_CLASS_MAPPINGS = {
    "VolcengineSubmitTask": VolcengineSubmitTask,
    "VolcengineQueryTask": VolcengineQueryTask
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VolcengineSubmitTask": "Volcengine Vision Submit",
    "VolcengineQueryTask": "Volcengine Vision Query"
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
