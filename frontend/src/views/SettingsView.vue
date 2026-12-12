<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <div class="page-title">个人设置</div>
        <div class="page-subtitle">管理你的个人信息与账号安全</div>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <div class="card-container">
          <div class="card-title">基本信息</div>
          <el-form ref="profileRef" :model="profile" :rules="profileRules" label-width="90px">
            <el-form-item label="用户名">
              <el-input :model-value="auth.user?.username" disabled />
            </el-form-item>
            <el-form-item label="昵称" prop="nickname">
              <el-input v-model="profile.nickname" maxlength="50" />
            </el-form-item>
            <el-form-item label="邮箱" prop="email">
              <el-input v-model="profile.email" />
            </el-form-item>
            <el-form-item label="注册时间">
              <el-input :model-value="auth.user?.date_joined" disabled />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="savingProfile" @click="saveProfile">保存资料</el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-col>
      <el-col :xs="24" :md="12">
        <div class="card-container">
          <div class="card-title">修改密码</div>
          <el-form ref="pwdRef" :model="pwd" :rules="pwdRules" label-width="90px">
            <el-form-item label="原密码" prop="old_password">
              <el-input v-model="pwd.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="pwd.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="确认新密码" prop="new_password2">
              <el-input v-model="pwd.new_password2" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="savingPwd" @click="savePassword">修改密码</el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { authApi } from '../api'

const auth = useAuthStore()
const router = useRouter()
const profileRef = ref()
const pwdRef = ref()
const savingProfile = ref(false)
const savingPwd = ref(false)

const profile = reactive({ nickname: '', email: '' })
const profileRules = {
  email: [{ type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
}
const pwd = reactive({ old_password: '', new_password: '', new_password2: '' })
const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 8, message: '密码至少 8 位', trigger: 'blur' },
  ],
  new_password2: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== pwd.new_password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

async function saveProfile() {
  await profileRef.value.validate()
  savingProfile.value = true
  try {
    await authApi.updateProfile({ nickname: profile.nickname, email: profile.email || '' })
    await auth.fetchProfile()
    ElMessage.success('资料已保存')
  } catch {
    // 拦截器已提示
  } finally {
    savingProfile.value = false
  }
}

async function savePassword() {
  await pwdRef.value.validate()
  savingPwd.value = true
  try {
    await authApi.changePassword({ old_password: pwd.old_password, new_password: pwd.new_password })
    ElMessage.success('密码已修改,请重新登录')
    auth.logout()
    router.push({ name: 'Login' })
  } catch {
    // 拦截器已提示
  } finally {
    savingPwd.value = false
  }
}

onMounted(() => {
  profile.nickname = auth.user?.nickname || ''
  profile.email = auth.user?.email || ''
})
</script>

<style scoped>
.card-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 18px;
}
</style>
