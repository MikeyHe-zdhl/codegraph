"""示例用户服务模块。"""


class UserService:
    """示例用户服务类。"""

    def get_user(self) -> str:
        """返回示例用户名。"""
        return "CodeGraph User"

    def create_user(self, name: str) -> str:
        """创建示例用户并返回用户名。"""
        return name
