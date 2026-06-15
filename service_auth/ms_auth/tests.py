from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from .models import Usuario, Rol, Cargo, CodigoRecuperacion

# pruebas de los modelos de autenticacion
class ModelTests(TestCase):
    def test_create_rol(self):
        # prueba que se pueda crear un rol y que al mostrarlo como texto quede bien
        rol = Rol.objects.create(nombre="Paciente")
        self.assertEqual(str(rol), "Paciente")

    def test_create_cargo(self):
        # prueba que se pueda crear un cargo y que su nombre se guarde sin problemas
        cargo = Cargo.objects.create(nombre="Jefe de sala")
        self.assertEqual(str(cargo), "Jefe de sala")

    def test_create_usuario(self):
        #prueba que se pueda crear un usuario con rol y que los datos queden bien guardados
        rol = Rol.objects.create(nombre="Medico")
        user = Usuario.objects.create_user(
            username="testuser",
            email="test@example.com",
            rut="12345678-9",
            password="password123",
            rol=rol
        )
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.rol.nombre, "Medico")

    def test_create_usuario_sin_rol(self):
        # prueba que se pueda crear un usuario sin asignarle ningun rol
        user = Usuario.objects.create_user(
            username="sinrol",
            email="sinrol@example.com",
            rut="99999999-9",
            password="password123"
        )
        self.assertIsNone(user.rol)

    def test_codigo_recuperacion_str(self):
        # prueba que el texto del codigo incluya el email y el valor del codigo
        codigo = CodigoRecuperacion.objects.create(email="test@example.com", codigo="123456")
        self.assertIn("test@example.com", str(codigo))
        self.assertIn("123456", str(codigo))

    def test_codigo_recuperacion_no_usado_por_defecto(self):
        # prueba que un codigo recien creado empiece como no usado
        codigo = CodigoRecuperacion.objects.create(email="test@example.com", codigo="654321")
        self.assertFalse(codigo.usado)

    def test_usuario_email_unico(self):
        # prueba que no se puedan crear dos usuarios con el mismo email
        Usuario.objects.create_user(
            username="user1", email="dup@example.com", rut="11111111-1", password="pass"
        )
        with self.assertRaises(Exception):
            Usuario.objects.create_user(
                username="user2", email="dup@example.com", rut="22222222-2", password="pass"
            )

    def test_usuario_rut_unico(self):
        # prueba que no se puedan crear dos usuarios con el mismo rut
        Usuario.objects.create_user(
            username="u1", email="e1@example.com", rut="55555555-5", password="pass"
        )
        with self.assertRaises(Exception):
            Usuario.objects.create_user(
                username="u2", email="e2@example.com", rut="55555555-5", password="pass"
            )


# pruebas para los endpoints de la api de autenticacion
class AuthAPITests(APITestCase):
    def setUp(self):
        # prepara los datos base que se usan en cada prueba
        self.rol_admin = Rol.objects.create(nombre="Administrador")
        # el viewset usa EsAdministrador que verifica si el rol tiene permisos de acceso
        self.admin_user = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            rut="1-1",
            password="adminpassword",
            rol=self.rol_admin
        )
        self.rol_paciente = Rol.objects.create(nombre="Paciente")

    def test_user_registration(self):
        # prueba que un usuario nuevo se pueda registrar correctamente
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password": "newpassword123",
            "rut": "22222222-2",
            "first_name": "New",
            "last_name": "User",
            "rol": self.rol_paciente.id
        }
        response = self.client.post('/api/auth/usuario/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Usuario.objects.filter(email="new@example.com").count(), 1)

    def test_login(self):
        # prueba que el login devuelva los tokens cuando las credenciales son correctas
        data = {
            "email": "admin@example.com",
            "password": "adminpassword"
        }
        response = self.client.post('/api/auth/login/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_credenciales_incorrectas(self):
        # prueba que el login falle si la contrasena es incorrecta
        data = {"email": "admin@example.com", "password": "contrasena_mal"}
        response = self.client.post('/api/auth/login/', data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_users_permissions(self):
        # prueba que sin autenticacion no se pueda ver la lista de usuarios
        response = self.client.get('/api/auth/usuario/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # y que el admin si pueda acceder a la lista
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/auth/usuario/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_usuario_sin_autenticar(self):
        # prueba que se pueda ver el perfil de un usuario sin necesidad de autenticarse
        response = self.client.get(f'/api/auth/usuario/{self.admin_user.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_rol(self):
        # prueba que se pueda crear un rol desde la api sin autenticacion
        response = self.client.post('/api/auth/rol/', {"nombre": "Enfermero"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_list_roles(self):
        # prueba que se pueda obtener la lista de roles
        response = self.client.get('/api/auth/rol/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_cargo(self):
        # prueba que se pueda crear un cargo desde la api
        response = self.client.post('/api/auth/cargo/', {"nombre": "Director medico"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_list_cargos(self):
        # prueba que se pueda obtener la lista de cargos registrados
        response = self.client.get('/api/auth/cargo/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_solicitar_recuperacion_ok(self):
        # prueba que se pueda pedir un codigo de recuperacion con un email registrado
        response = self.client.post('/api/auth/solicitar-recuperacion/', {"email": "admin@example.com"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("codigo", response.data)

    def test_solicitar_recuperacion_email_no_existe(self):
        # prueba que falle si el email no pertenece a ningun usuario del sistema
        response = self.client.post('/api/auth/solicitar-recuperacion/', {"email": "noexiste@example.com"})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_solicitar_recuperacion_sin_email(self):
        # prueba que falle si no se manda el email en la peticion
        response = self.client.post('/api/auth/solicitar-recuperacion/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verificar_codigo_ok(self):
        # prueba que la verificacion sea exitosa cuando el codigo existe y es valido
        CodigoRecuperacion.objects.create(email="admin@example.com", codigo="111222")
        response = self.client.post('/api/auth/verificar-codigo/', {
            "email": "admin@example.com",
            "codigo": "111222"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_verificar_codigo_invalido(self):
        # prueba que la verificacion falle si el codigo no existe
        response = self.client.post('/api/auth/verificar-codigo/', {
            "email": "admin@example.com",
            "codigo": "000000"
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verificar_codigo_sin_datos(self):
        # prueba que falle si no se mandan los campos requeridos en la peticion
        response = self.client.post('/api/auth/verificar-codigo/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verificar_codigo_ya_usado(self):
        # prueba que un codigo que ya fue usado no se pueda usar de nuevo
        CodigoRecuperacion.objects.create(email="admin@example.com", codigo="555666", usado=True)
        response = self.client.post('/api/auth/verificar-codigo/', {
            "email": "admin@example.com",
            "codigo": "555666"
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verificar_codigo_expirado(self):
        # prueba que un codigo de mas de 15 minutos sea rechazado como expirado
        codigo_viejo = CodigoRecuperacion.objects.create(
            email="admin@example.com", codigo="777888"
        )
        # se mueve la fecha de creacion al pasado para simular la expiracion
        CodigoRecuperacion.objects.filter(pk=codigo_viejo.pk).update(
            creado_en=timezone.now() - timedelta(minutes=20)
        )
        response = self.client.post('/api/auth/verificar-codigo/', {
            "email": "admin@example.com",
            "codigo": "777888"
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_restablecer_contrasena_ok(self):
        # prueba que se pueda cambiar la contrasena cuando el codigo es valido
        CodigoRecuperacion.objects.create(email="admin@example.com", codigo="999000")
        response = self.client.post('/api/auth/restablecer-contrasena/', {
            "email": "admin@example.com",
            "codigo": "999000",
            "password": "nuevaContrasena123"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # verifica que el codigo haya quedado marcado como usado
        self.assertTrue(CodigoRecuperacion.objects.get(codigo="999000").usado)

    def test_restablecer_contrasena_codigo_invalido(self):
        # prueba que no se pueda cambiar la contrasena con un codigo que no existe
        response = self.client.post('/api/auth/restablecer-contrasena/', {
            "email": "admin@example.com",
            "codigo": "000000",
            "password": "nuevaContrasena123"
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_restablecer_contrasena_sin_campos(self):
        # prueba que falle si no se mandan todos los campos necesarios
        response = self.client.post('/api/auth/restablecer-contrasena/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_usuario_requiere_permisos(self):
        # prueba que no se pueda editar un usuario sin estar autenticado
        otro_user = Usuario.objects.create_user(
            username="otro", email="otro@example.com", rut="33333333-3", password="pass"
        )
        response = self.client.patch(f'/api/auth/usuario/{otro_user.id}/', {"first_name": "Cambiado"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_usuario_requiere_permisos(self):
        # prueba que no se pueda eliminar un usuario sin autenticarse como admin
        otro_user = Usuario.objects.create_user(
            username="borrable", email="borrar@example.com", rut="44444444-4", password="pass"
        )
        response = self.client.delete(f'/api/auth/usuario/{otro_user.id}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_registro_con_rut_espacios_se_limpia(self):
        # prueba que el rut con espacios al principio o al final se limpie correctamente
        data = {
            "username": "rutspace",
            "email": "space@example.com",
            "password": "pass12345",
            "rut": "  66666666-6  ",
            "rol": self.rol_paciente.id
        }
        response = self.client.post('/api/auth/usuario/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        usuario = Usuario.objects.get(email="space@example.com")
        self.assertEqual(usuario.rut, "66666666-6")
