import json
from .utils import VolcengineSigner, make_request

class VolcengineSubmitTask:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "access_key": ("STRING", {"multiline": False}),
                "secret_key": ("STRING", {"multiline": False}),
                "prompt": ("STRING", {"multiline": True, "default": ""}), 
                "json_params": ("STRING", {"multiline": True, "default": "{}"}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("task_id", "response")
    FUNCTION = "submit_task"
    CATEGORY = "Volcengine/VisionAI"

    def submit_task(self, access_key, secret_key, prompt, json_params):
        try:
            params = json.loads(json_params)
        except:
            params = {}
        
        # Merge prompt if not in params
        if "prompt" not in params and prompt:
            params["prompt"] = prompt
            
        # Ensure req_key is set
        if "req_key" not in params:
            params["req_key"] = "jimeng_t2i_v40"
            
        # API details
        host = params.get("host", "visual.volcengineapi.com")
        # Remove host from params to avoid sending it in body
        if "host" in params:
            del params["host"]

        path = "/"
        method = "POST"
        query_params = {
            "Action": "CVSync2AsyncSubmitTask",
            "Version": "2022-08-31"
        }
        
        body = json.dumps(params)
        
        signer = VolcengineSigner(access_key, secret_key, host=host)
        headers = signer.get_signature(method, path, query_params, body)
        
        # Construct URL
        url = f"https://{host}{path}?Action={query_params['Action']}&Version={query_params['Version']}"
        
        response_text = make_request(method, url, headers, body)
        
        try:
            resp_json = json.loads(response_text)
            task_id = ""
            # Handle standard Volcengine response structure
            if "Result" in resp_json and "TaskID" in resp_json["Result"]:
                task_id = resp_json["Result"]["TaskID"]
            elif "data" in resp_json and "task_id" in resp_json["data"]:
                task_id = resp_json["data"]["task_id"]
            
            return (task_id, response_text)
        except:
            return ("", response_text)

class VolcengineQueryTask:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "access_key": ("STRING", {"multiline": False}),
                "secret_key": ("STRING", {"multiline": False}),
                "task_id": ("STRING", {"multiline": False}),
            },
            "optional": {
                "host": ("STRING", {"multiline": False, "default": "visual.volcengineapi.com"}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("status", "image_urls_json", "response")
    FUNCTION = "query_task"
    CATEGORY = "Volcengine/VisionAI"

    def query_task(self, access_key, secret_key, task_id, host="visual.volcengineapi.com"):
        path = "/"
        method = "GET"
        query_params = {
            "Action": "CVSync2AsyncGetResult",
            "Version": "2022-08-31",
            "TaskID": task_id
        }
        
        signer = VolcengineSigner(access_key, secret_key, host=host)
        headers = signer.get_signature(method, path, query_params, "")
        
        url = f"https://{host}{path}?Action={query_params['Action']}&Version={query_params['Version']}&TaskID={task_id}"
        
        response_text = make_request(method, url, headers)
        
        status = "unknown"
        image_urls = []
        
        try:
            resp_json = json.loads(response_text)
            
            # Helper to extract status and data
            r_data = None
            if "Result" in resp_json:
                status = resp_json["Result"].get("Status", "unknown")
                if "RespData" in resp_json["Result"]:
                    r_data = resp_json["Result"]["RespData"]
            elif "data" in resp_json:
                status = resp_json["data"].get("status", "unknown")
                if "resp_data" in resp_json["data"]:
                    r_data = resp_json["data"]["resp_data"]
            
            if r_data:
                if isinstance(r_data, str):
                    try:
                        r_data = json.loads(r_data)
                    except:
                        pass
                
                if isinstance(r_data, dict):
                    if "image_urls" in r_data:
                        image_urls = r_data["image_urls"]
                    elif "results" in r_data: # Sometimes results list
                        image_urls = [x.get("url") for x in r_data["results"] if "url" in x]

            return (status, json.dumps(image_urls), response_text)
        except Exception as e:
            return ("error", "[]", f"Error: {str(e)}\nResponse: {response_text}")
