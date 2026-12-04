from dataclasses import dataclass

from jinja2 import Template


@dataclass
class Stu:
    name: str
    age: int
    is_vip: bool


tpl_text = """
用户列表：
{% for user in user_list %}------------------------
用户名：{{ user.name }}
年龄：{{ user.age }}
{% if user.is_vip %}身份：VIP用户
{% else %}普通用户
{% endif %}{% endfor %}
{% if admin %}
管理员名称：{{ admin.name }}
{% endif %}
"""

template = Template(tpl_text)

data = {"user_list": [
     Stu("张三", 22, True),
     Stu("李四", 18, False),
     Stu("王五", 30, True),],
"admin": Stu("管理员", 99, True)
}

res = template.render(**data)
print(res)