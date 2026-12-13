from array import array
import math


class Vec3:
    """Vector 3D ligero."""

    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __add__(self, other):
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar):
        return Vec3(self.x * scalar, self.y * scalar, self.z * scalar)

    def dot(self, other):
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other):
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def normalize(self):
        length = math.sqrt(self.dot(self))
        if length <= 1e-8:
            return Vec3()
        return self * (1.0 / length)


class Mat4:
    """Matriz 4x4 en orden column-major, compatible con OpenGL."""

    __slots__ = ("m",)

    def __init__(self, values=None):
        if values is None:
            values = [
                1.0, 0.0, 0.0, 0.0,
                0.0, 1.0, 0.0, 0.0,
                0.0, 0.0, 1.0, 0.0,
                0.0, 0.0, 0.0, 1.0,
            ]
        if len(values) != 16:
            raise ValueError("Una matriz 4x4 debe contener 16 valores")
        self.m = [float(value) for value in values]

    @staticmethod
    def perspective(fov_deg, aspect, near, far):
        if not 0.0 < fov_deg < 180.0:
            raise ValueError("El campo de visión debe estar entre 0 y 180 grados")
        if aspect <= 0.0 or near <= 0.0 or far <= near:
            raise ValueError("Se requieren aspect > 0 y 0 < near < far")

        f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
        nf = 1.0 / (near - far)
        return Mat4([
            f / aspect, 0.0, 0.0, 0.0,
            0.0, f, 0.0, 0.0,
            0.0, 0.0, (far + near) * nf, -1.0,
            0.0, 0.0, (2.0 * far * near) * nf, 0.0,
        ])

    @staticmethod
    def rotation_y(radians):
        cosine, sine = math.cos(radians), math.sin(radians)
        return Mat4([
            cosine, 0.0, sine, 0.0,
            0.0, 1.0, 0.0, 0.0,
            -sine, 0.0, cosine, 0.0,
            0.0, 0.0, 0.0, 1.0,
        ])

    @staticmethod
    def translation(x, y, z):
        return Mat4([
            1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            x, y, z, 1.0,
        ])

    @staticmethod
    def look_at(eye, target, up=None):
        if up is None:
            up = Vec3(0.0, 1.0, 0.0)
        forward = (target - eye).normalize()
        right = forward.cross(up).normalize()
        if forward.dot(forward) <= 1e-8 or right.dot(right) <= 1e-8:
            raise ValueError("La cámara necesita una dirección y un vector arriba válidos")
        camera_up = right.cross(forward).normalize()
        return Mat4([
            right.x, camera_up.x, -forward.x, 0.0,
            right.y, camera_up.y, -forward.y, 0.0,
            right.z, camera_up.z, -forward.z, 0.0,
            -right.dot(eye), -camera_up.dot(eye), forward.dot(eye), 1.0,
        ])

    def multiply(self, other):
        left = self.m
        right = other.m
        result = [0.0] * 16
        for column in range(4):
            for row in range(4):
                result[column * 4 + row] = sum(
                    left[index * 4 + row] * right[column * 4 + index]
                    for index in range(4)
                )
        return Mat4(result)

    def transform_vec4(self, vector):
        m = self.m
        return (
            vector.x * m[0] + vector.y * m[4] + vector.z * m[8] + m[12],
            vector.x * m[1] + vector.y * m[5] + vector.z * m[9] + m[13],
            vector.x * m[2] + vector.y * m[6] + vector.z * m[10] + m[14],
            vector.x * m[3] + vector.y * m[7] + vector.z * m[11] + m[15],
        )

    def transform_vec3(self, vector):
        x, y, z, w = self.transform_vec4(vector)
        if abs(w) > 1e-8 and w != 1.0:
            inverse_w = 1.0 / w
            return Vec3(x * inverse_w, y * inverse_w, z * inverse_w), w
        return Vec3(x, y, z), w


class Camera3D:
    """Cámara en primera persona o seguimiento en tercera persona."""

    def __init__(self, position=None, yaw=0.0, pitch=-0.25):
        self.position = position or Vec3(0.0, 4.0, 10.0)
        self.yaw = float(yaw)
        self.pitch = max(-1.45, min(1.45, float(pitch)))
        self.follow_target = None
        self.follow_distance = 6.0
        self.follow_height = 2.0
        self.follow_look_height = 1.2

    def view_matrix(self):
        if self.follow_target is not None:
            forward = Vec3(math.sin(self.yaw), 0.0, -math.cos(self.yaw))
            horizontal_distance = self.follow_distance * math.cos(self.pitch)
            self.position = (
                self.follow_target
                - forward * horizontal_distance
                + Vec3(
                    0.0,
                    self.follow_height - math.sin(self.pitch) * self.follow_distance,
                    0.0,
                )
            )
            target = self.follow_target + Vec3(0.0, self.follow_look_height, 0.0)
            return Mat4.look_at(self.position, target)

        horizontal = math.cos(self.pitch)
        direction = Vec3(
            math.sin(self.yaw) * horizontal,
            math.sin(self.pitch),
            -math.cos(self.yaw) * horizontal,
        )
        return Mat4.look_at(self.position, self.position + direction)

    def look(self, delta_x, delta_y, sensitivity=0.004):
        self.yaw += delta_x * sensitivity
        self.pitch = max(
            -1.45,
            min(1.45, self.pitch - delta_y * sensitivity),
        )

    def look_direction(self):
        if self.follow_target is not None:
            target = self.follow_target + Vec3(
                0.0, self.follow_look_height, 0.0
            )
            return (target - self.position).normalize()
        horizontal = math.cos(self.pitch)
        return Vec3(
            math.sin(self.yaw) * horizontal,
            math.sin(self.pitch),
            -math.cos(self.yaw) * horizontal,
        ).normalize()

    def screen_ray(self, ndc_x, ndc_y, vertical_fov, aspect):
        if not 0.0 < vertical_fov < 180.0 or aspect <= 0.0:
            raise ValueError("Se requiere FOV entre 0 y 180 y aspect > 0")
        forward = self.look_direction()
        right = forward.cross(Vec3(0.0, 1.0, 0.0)).normalize()
        if right.dot(right) <= 1e-8:
            right = Vec3(1.0, 0.0, 0.0)
        camera_up = right.cross(forward).normalize()
        scale = math.tan(math.radians(vertical_fov) * 0.5)
        return (
            forward
            + right * (ndc_x * aspect * scale)
            + camera_up * (ndc_y * scale)
        ).normalize()

    def move(self, forward, right, vertical, delta_time, speed=4.0):
        horizontal_forward = Vec3(math.sin(self.yaw), 0.0, -math.cos(self.yaw))
        horizontal_right = Vec3(math.cos(self.yaw), 0.0, math.sin(self.yaw))
        distance = speed * delta_time
        self.position = self.position + horizontal_forward * (forward * distance)
        self.position = self.position + horizontal_right * (right * distance)
        self.position.y += vertical * distance

    def follow(self, target, distance=None, height=None, look_height=None):
        self.follow_target = target
        if distance is not None:
            self.follow_distance = max(3.0, min(10.0, float(distance)))
        if height is not None:
            self.follow_height = float(height)
        if look_height is not None:
            self.follow_look_height = float(look_height)
        return self.view_matrix()


class VoxelPlayer:
    """Personaje con gravedad, salto y colisiones con el terreno voxel."""

    def __init__(self, terrain, position=None):
        if position is None:
            position = Vec3(0.0, 0.0, 0.0)
        self.radius = 0.22
        floor = self._floor_at(terrain, position.x, position.z)
        if floor is None:
            raise ValueError("El personaje debe iniciar dentro del terreno")
        self.position = Vec3(position.x, floor, position.z)
        self.velocity_y = 0.0
        self.grounded = True
        self.yaw = 0.0
        self.walk_phase = 0.0
        self.step_height = 0.55
        self.speed = 3.5
        self.jump_speed = 6.0
        self.gravity = 16.0

    def _floor_at(self, terrain, x, z):
        floors = []
        for offset_x, offset_z in (
            (0.0, 0.0),
            (-self.radius, -self.radius),
            (-self.radius, self.radius),
            (self.radius, -self.radius),
            (self.radius, self.radius),
        ):
            floor = terrain.surface_height(x + offset_x, z + offset_z)
            if floor is None:
                return None
            floors.append(floor)
        return max(floors)

    def intersects_block(self, terrain, block):
        if terrain.block_type(block) == "water":
            return False
        min_x, min_y, min_z, max_x, max_y, max_z = terrain.block_world_bounds(block)
        player_min_x = self.position.x - self.radius
        player_max_x = self.position.x + self.radius
        player_min_y = self.position.y
        player_max_y = self.position.y + 1.8
        player_min_z = self.position.z - self.radius
        player_max_z = self.position.z + self.radius
        return (
            player_min_x < max_x and player_max_x > min_x
            and player_min_y < max_y and player_max_y > min_y
            and player_min_z < max_z and player_max_z > min_z
        )

    def update(self, terrain, forward, right, camera_yaw, delta_time, jump=False):
        delta_time = max(0.0, min(float(delta_time), 0.1))
        forward_x = math.sin(camera_yaw)
        forward_z = -math.cos(camera_yaw)
        right_x = math.cos(camera_yaw)
        right_z = math.sin(camera_yaw)
        move_x = forward_x * forward + right_x * right
        move_z = forward_z * forward + right_z * right
        move_length = math.hypot(move_x, move_z)

        if move_length > 1e-8:
            move_x /= move_length
            move_z /= move_length
            self.yaw = math.atan2(move_x, -move_z)
            self.walk_phase += delta_time * 10.0

        if jump and self.grounded:
            self.velocity_y = self.jump_speed
            self.grounded = False

        was_grounded = self.grounded
        horizontal_distance = self.speed * delta_time
        candidate_x = self.position.x + move_x * horizontal_distance
        candidate_floor_x = self._floor_at(terrain, candidate_x, self.position.z)
        if candidate_floor_x is not None:
            if not was_grounded or candidate_floor_x <= self.position.y + self.step_height:
                self.position.x = candidate_x

        candidate_z = self.position.z + move_z * horizontal_distance
        candidate_floor_z = self._floor_at(terrain, self.position.x, candidate_z)
        if candidate_floor_z is not None:
            if not was_grounded or candidate_floor_z <= self.position.y + self.step_height:
                self.position.z = candidate_z

        self.velocity_y -= self.gravity * delta_time
        self.position.y += self.velocity_y * delta_time
        floor = self._floor_at(terrain, self.position.x, self.position.z)
        if floor is not None and self.position.y <= floor:
            self.position.y = floor
            self.velocity_y = 0.0
            self.grounded = True
        else:
            self.grounded = False


class Mesh:
    """Geometría formada por aristas y triángulos opcionalmente coloreados."""

    def __init__(
        self,
        vertices,
        edges,
        faces=None,
        face_colors=None,
        cull_backfaces=False,
    ):
        self.vertices = vertices
        self.edges = edges
        self.faces = faces or []
        if face_colors is None:
            face_colors = [(220, 220, 220)] * len(self.faces)
        if len(face_colors) != len(self.faces):
            raise ValueError("Cada triángulo debe tener un color")
        self.face_colors = face_colors
        self.cull_backfaces = cull_backfaces


BLOCK_TYPES = (
    "grass",
    "dirt",
    "stone",
    "wood",
    "leaves",
    "wool",
    "sand",
    "gravel",
    "water",
)
BLOCK_NAMES = {
    "grass": "Pasto",
    "dirt": "Tierra",
    "stone": "Piedra",
    "wood": "Madera",
    "leaves": "Hojas",
    "wool": "Lana",
    "sand": "Arena",
    "gravel": "Grava",
    "water": "Agua",
}
SOLID_BLOCK_TYPES = frozenset(BLOCK_TYPES) - {"water"}
MAX_FLUID_LEVEL = 4
BLOCK_FACE_COLORS = {
    "grass": ((78, 165, 75), (116, 112, 64)),
    "dirt": ((132, 88, 59), (132, 88, 59)),
    "stone": ((145, 150, 155), (91, 101, 111)),
    "wood": ((141, 110, 99), (120, 84, 67)),
    "leaves": ((56, 142, 60), (45, 115, 49)),
    "wool": ((236, 240, 241), (205, 210, 211)),
    "sand": ((241, 196, 15), (210, 168, 30)),
    "gravel": ((125, 125, 125), (105, 105, 105)),
    "water": ((55, 145, 205), (38, 115, 180)),
}


class AdaptiveQualityController:
    """Reduce render resolution under load and restore it after sustained headroom."""

    def __init__(
        self,
        selected_index,
        minimum_index=0,
        maximum_index=3,
        overload_ms=28.0,
        recovery_ms=18.0,
        frames_to_lower=5,
        frames_to_raise=90,
    ):
        self.minimum_index = minimum_index
        self.maximum_index = maximum_index
        self.overload_ms = float(overload_ms)
        self.recovery_ms = float(recovery_ms)
        self.frames_to_lower = frames_to_lower
        self.frames_to_raise = frames_to_raise
        if (
            isinstance(minimum_index, bool)
            or isinstance(maximum_index, bool)
            or not isinstance(minimum_index, int)
            or not isinstance(maximum_index, int)
            or minimum_index < 0
            or maximum_index < minimum_index
        ):
            raise ValueError("El rango de calidad no es válido")
        if (
            not math.isfinite(self.overload_ms)
            or not math.isfinite(self.recovery_ms)
            or self.recovery_ms < 0
            or self.overload_ms <= self.recovery_ms
        ):
            raise ValueError("Los límites de rendimiento no son válidos")
        if (
            isinstance(frames_to_lower, bool)
            or isinstance(frames_to_raise, bool)
            or not isinstance(frames_to_lower, int)
            or not isinstance(frames_to_raise, int)
            or frames_to_lower < 1
            or frames_to_raise < 1
        ):
            raise ValueError("Los contadores de cuadros deben ser positivos")
        self.selected_index = selected_index
        self.current_index = selected_index
        self._slow_frames = 0
        self._fast_frames = 0
        self._validate_index(selected_index)

    def _validate_index(self, index):
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or index < self.minimum_index
            or index > self.maximum_index
        ):
            raise ValueError("El nivel de calidad está fuera de rango")

    def select(self, index):
        self._validate_index(index)
        self.selected_index = index
        self.current_index = index
        self._slow_frames = 0
        self._fast_frames = 0

    def update(self, frame_time_ms):
        frame_time_ms = float(frame_time_ms)
        if not math.isfinite(frame_time_ms) or frame_time_ms < 0:
            raise ValueError("El tiempo de cuadro debe ser finito y no negativo")

        if frame_time_ms >= self.overload_ms:
            self._slow_frames += 1
            self._fast_frames = 0
            if (
                self._slow_frames >= self.frames_to_lower
                and self.current_index > self.minimum_index
            ):
                self.current_index -= 1
                self._slow_frames = 0
        elif (
            frame_time_ms <= self.recovery_ms
            and self.current_index < self.selected_index
        ):
            self._fast_frames += 1
            self._slow_frames = 0
            if self._fast_frames >= self.frames_to_raise:
                self.current_index += 1
                self._fast_frames = 0
        else:
            self._slow_frames = 0
            self._fast_frames = 0
        return self.current_index


class VoxelInventory:
    """Inventario pequeño de bloques minados para construir."""

    def __init__(self):
        self.counts = {block_type: 0 for block_type in BLOCK_TYPES}
        self.selected_type = BLOCK_TYPES[0]

    def count(self, block_type):
        if block_type not in self.counts:
            raise ValueError(f"Tipo de bloque desconocido: {block_type}")
        return self.counts[block_type]

    def add(self, block_type, amount=1):
        if block_type not in self.counts:
            raise ValueError(f"Tipo de bloque desconocido: {block_type}")
        if amount <= 0:
            raise ValueError("La cantidad agregada debe ser positiva")
        had_blocks = self.total() > 0
        self.counts[block_type] += amount
        if not had_blocks:
            self.selected_type = block_type

    def consume_selected(self):
        if self.count(self.selected_type) <= 0:
            return False
        self.counts[self.selected_type] -= 1
        if self.count(self.selected_type) == 0 and self.total() > 0:
            self.select_next_available()
        return True

    def select_next_available(self):
        start = BLOCK_TYPES.index(self.selected_type)
        for offset in range(1, len(BLOCK_TYPES) + 1):
            block_type = BLOCK_TYPES[(start + offset) % len(BLOCK_TYPES)]
            if self.count(block_type) > 0:
                self.selected_type = block_type
                return block_type
        return None

    def place_block(self, terrain, player, position):
        if self.count(self.selected_type) <= 0:
            return False
        if not terrain.block_in_bounds(position) or position in terrain.blocks:
            return False
        if player.intersects_block(terrain, position):
            return False
        if not terrain.add_block(position, self.selected_type):
            return False
        self.consume_selected()
        return True

    def total(self):
        return sum(self.counts.values())


class VoxelTerrainMesh(Mesh):
    """Render mesh with a height map used for player ground collision."""

    FACE_DEFINITIONS = (
        ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
        ((1, 0, 0), ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1))),
        ((0, -1, 0), ((0, 0, 1), (0, 0, 0), (1, 0, 0), (1, 0, 1))),
        ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
        ((0, 0, -1), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0))),
        ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    )

    def __init__(
        self,
        width,
        depth,
        blocks,
        offset_y=1.5,
        block_types=None,
        fluid_levels=None,
    ):
        super().__init__([], [], [], [], cull_backfaces=True)
        self.width = width
        self.depth = depth
        self.offset_y = offset_y
        self.blocks = {tuple(block): "dirt" for block in blocks}
        self._assign_default_block_types()
        if block_types is not None:
            for block, block_type in block_types.items():
                block = tuple(block)
                if block not in self.blocks:
                    raise ValueError("El guardado asigna material a un bloque inexistente")
                if block_type not in BLOCK_TYPES:
                    raise ValueError(f"Tipo de bloque desconocido: {block_type}")
                self.blocks[block] = block_type
        self.fluid_levels = {
            block: MAX_FLUID_LEVEL
            for block, block_type in self.blocks.items()
            if block_type == "water"
        }
        if fluid_levels is not None:
            for block, level in fluid_levels.items():
                block = tuple(block)
                if self.blocks.get(block) != "water":
                    raise ValueError("El nivel de fluido requiere un bloque de agua")
                if (
                    isinstance(level, bool)
                    or not isinstance(level, int)
                    or not 1 <= level <= MAX_FLUID_LEVEL
                ):
                    raise ValueError("El nivel de agua está fuera de rango")
                self.fluid_levels[block] = level
        self.heights = []
        self.rebuild_mesh()

    def _assign_default_block_types(self):
        heights = [[0 for _ in range(self.depth)] for _ in range(self.width)]
        for (x, y, z), block_type in self.blocks.items():
            if block_type not in SOLID_BLOCK_TYPES:
                continue
            if 0 <= x < self.width and 0 <= z < self.depth:
                heights[x][z] = max(heights[x][z], y + 1)

        for x, y, z in self.blocks:
            if not (0 <= x < self.width and 0 <= z < self.depth):
                raise ValueError("Los bloques iniciales deben estar dentro del terreno")
            if y == heights[x][z] - 1:
                self.blocks[(x, y, z)] = "grass"
            elif y == 0:
                self.blocks[(x, y, z)] = "stone"
            else:
                self.blocks[(x, y, z)] = "dirt"

    def rebuild_mesh(self):
        heights = [[0 for _ in range(self.depth)] for _ in range(self.width)]
        for (x, y, z), block_type in self.blocks.items():
            if block_type not in SOLID_BLOCK_TYPES:
                continue
            if 0 <= x < self.width and 0 <= z < self.depth:
                heights[x][z] = max(heights[x][z], y + 1)

        vertices = []
        vertex_indices = {}
        faces = []
        face_colors = []
        offset_x = self.width * 0.5
        offset_z = self.depth * 0.5

        def vertex_index(point):
            if point not in vertex_indices:
                vertex_indices[point] = len(vertices)
                vertices.append(Vec3(
                    point[0] - offset_x,
                    point[1] - self.offset_y,
                    point[2] - offset_z,
                ))
            return vertex_indices[point]

        for block in self.blocks:
            x, y, z = block
            block_type = self.blocks[block]
            for direction, corners in self.FACE_DEFINITIONS:
                neighbor = (
                    x + direction[0],
                    y + direction[1],
                    z + direction[2],
                )
                if neighbor in self.blocks:
                    continue
                points = [
                    (x + corner[0], y + corner[1], z + corner[2])
                    for corner in corners
                ]
                indices = [vertex_index(point) for point in points]
                faces.extend((
                    (indices[0], indices[1], indices[2]),
                    (indices[0], indices[2], indices[3]),
                ))

                if direction == (0, 1, 0):
                    face_color = BLOCK_FACE_COLORS[block_type][0]
                elif direction == (0, -1, 0):
                    face_color = (54, 51, 47)
                else:
                    face_color = BLOCK_FACE_COLORS[block_type][1]
                face_colors.extend((face_color, face_color))

        self.vertices = vertices
        self.faces = faces
        self.face_colors = face_colors
        self.heights = heights

    def surface_height(self, world_x, world_z):
        block_x = math.floor(world_x + self.width * 0.5)
        block_z = math.floor(world_z + self.depth * 0.5)
        if not (0 <= block_x < self.width and 0 <= block_z < self.depth):
            return None
        height = self.heights[block_x][block_z]
        if height <= 0:
            return None
        return height - self.offset_y

    def block_in_bounds(self, block):
        x, y, z = block
        return (
            0 <= x < self.width
            and 0 <= z < self.depth
            and y >= 0
        )

    def add_block(self, block, block_type="dirt"):
        if block_type not in BLOCK_TYPES:
            raise ValueError(f"Tipo de bloque desconocido: {block_type}")
        if not self.block_in_bounds(block) or block in self.blocks:
            return False
        self.blocks[block] = block_type
        if block_type == "water":
            self.fluid_levels[block] = MAX_FLUID_LEVEL
        self.rebuild_mesh()
        return True

    def remove_block(self, block):
        if block not in self.blocks:
            return None
        block_type = self.blocks.pop(block)
        self.fluid_levels.pop(block, None)
        self.rebuild_mesh()
        return block_type

    def block_type(self, block):
        return self.blocks.get(block)

    def flow_fluids(self, max_updates=16):
        if isinstance(max_updates, bool) or not isinstance(max_updates, int) or max_updates < 1:
            raise ValueError("max_updates debe ser un entero positivo")

        water_blocks = list(self.fluid_levels)
        changed = False
        for block in water_blocks[:max_updates]:
            if self.blocks.get(block) != "water":
                continue
            x, y, z = block
            below = (x, y - 1, z)
            if self.block_in_bounds(below) and below not in self.blocks:
                self.blocks[below] = "water"
                self.fluid_levels[below] = self.fluid_levels.pop(block)
                del self.blocks[block]
                changed = True
                continue

            level = self.fluid_levels[block]
            if level <= 1:
                continue
            for neighbor in (
                (x - 1, y, z),
                (x + 1, y, z),
                (x, y, z - 1),
                (x, y, z + 1),
            ):
                if self.block_in_bounds(neighbor) and neighbor not in self.blocks:
                    self.blocks[neighbor] = "water"
                    self.fluid_levels[block] = level - 1
                    self.fluid_levels[neighbor] = 1
                    changed = True
                    break

        if changed:
            self.rebuild_mesh()
        return changed

    def raycast(self, origin, direction, max_distance=6.0):
        direction = direction.normalize()
        if direction.dot(direction) <= 1e-8:
            raise ValueError("La dirección del rayo no puede ser cero")

        cell = [
            math.floor(origin.x + self.width * 0.5),
            math.floor(origin.y + self.offset_y),
            math.floor(origin.z + self.depth * 0.5),
        ]
        origins = (origin.x, origin.y, origin.z)
        directions = (direction.x, direction.y, direction.z)
        offsets = (self.width * 0.5, self.offset_y, self.depth * 0.5)
        steps = []
        max_steps = []
        delta_steps = []

        for axis, (axis_origin, axis_direction, offset) in enumerate(
            zip(origins, directions, offsets)
        ):
            step = 1 if axis_direction > 0 else (-1 if axis_direction < 0 else 0)
            steps.append(step)
            if step == 0:
                max_steps.append(math.inf)
                delta_steps.append(math.inf)
                continue
            boundary = cell[axis] + (1 if step > 0 else 0) - offset
            max_steps.append((boundary - axis_origin) / axis_direction)
            delta_steps.append(abs(1.0 / axis_direction))

        previous = None
        distance = 0.0
        while distance <= max_distance:
            current = tuple(cell)
            if current in self.blocks:
                return current, previous
            if not self.block_in_bounds(current):
                return None

            axis = min(range(3), key=max_steps.__getitem__)
            distance = max_steps[axis]
            max_steps[axis] += delta_steps[axis]
            previous = current
            cell[axis] += steps[axis]
        return None

    def block_world_bounds(self, block):
        x, y, z = block
        min_x = x - self.width * 0.5
        min_y = y - self.offset_y
        min_z = z - self.depth * 0.5
        return (
            min_x, min_y, min_z,
            min_x + 1.0, min_y + 1.0, min_z + 1.0,
        )


class RenderCore:
    """Rasterizador por software de triángulos y aristas para el motor 3D."""

    def __init__(self, width, height):
        if width <= 0 or height <= 0:
            raise ValueError("El framebuffer debe tener dimensiones positivas")
        self.width = int(width)
        self.height = int(height)
        self.half_w = (self.width - 1) * 0.5
        self.half_h = (self.height - 1) * 0.5
        self.framebuffer = bytearray(self.width * self.height * 3)
        self.depth_buffer = array("f", [1.0]) * (self.width * self.height)
        self.batch_queue = []

    @staticmethod
    def _color_bytes(color):
        if len(color) != 3:
            raise ValueError("El color debe contener tres canales RGB")
        return bytes(max(0, min(255, int(channel))) for channel in color)

    def clear(self, r=0, g=0, b=0):
        self.framebuffer[:] = self._color_bytes((r, g, b)) * (
            self.width * self.height
        )
        self.depth_buffer[:] = array("f", [1.0]) * (
            self.width * self.height
        )

    def set_pixel(self, x, y, r, g, b):
        if 0 <= x < self.width and 0 <= y < self.height:
            index = (y * self.width + x) * 3
            self.framebuffer[index:index + 3] = self._color_bytes((r, g, b))

    def draw_line(self, x0, y0, x1, y1, color=(0, 255, 70)):
        clipped = self._clip_screen_line(x0, y0, x1, y1)
        if clipped is None:
            return
        x0, y0, x1, y1 = (int(round(value)) for value in clipped)
        red, green, blue = self._color_bytes(color)

        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        step_x = 1 if x0 < x1 else -1
        step_y = 1 if y0 < y1 else -1
        error = dx + dy
        pixel_index = (y0 * self.width + x0) * 3
        step_x_bytes = step_x * 3
        step_y_bytes = step_y * self.width * 3
        framebuffer = self.framebuffer

        while True:
            framebuffer[pixel_index] = red
            framebuffer[pixel_index + 1] = green
            framebuffer[pixel_index + 2] = blue
            if x0 == x1 and y0 == y1:
                break
            twice_error = 2 * error
            if twice_error >= dy:
                error += dy
                x0 += step_x
                pixel_index += step_x_bytes
            if twice_error <= dx:
                error += dx
                y0 += step_y
                pixel_index += step_y_bytes

    def _clip_screen_line(self, x0, y0, x1, y1):
        x0, y0, x1, y1 = map(float, (x0, y0, x1, y1))
        dx = x1 - x0
        dy = y1 - y0
        t0, t1 = 0.0, 1.0
        boundaries = (
            (-dx, x0),
            (dx, self.width - 1 - x0),
            (-dy, y0),
            (dy, self.height - 1 - y0),
        )
        for denominator, numerator in boundaries:
            if denominator == 0.0:
                if numerator < 0.0:
                    return None
                continue
            ratio = numerator / denominator
            if denominator < 0.0:
                if ratio > t1:
                    return None
                t0 = max(t0, ratio)
            else:
                if ratio < t0:
                    return None
                t1 = min(t1, ratio)
        return (
            x0 + t0 * dx,
            y0 + t0 * dy,
            x0 + t1 * dx,
            y0 + t1 * dy,
        )

    def submit_batch(self, mesh, model_matrix, color=(0, 255, 70)):
        self.batch_queue.append((mesh, model_matrix, color))

    def _rasterize_triangle(
        self,
        point_a,
        point_b,
        point_c,
        color,
        cull_backface=False,
    ):
        ax, ay, az = point_a
        bx, by, bz = point_b
        cx, cy, cz = point_c
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) <= 1e-8:
            return
        if cull_backface and area >= 0.0:
            return

        min_x = max(0, int(math.floor(min(ax, bx, cx))))
        max_x = min(self.width - 1, int(math.ceil(max(ax, bx, cx))))
        min_y = max(0, int(math.floor(min(ay, by, cy))))
        max_y = min(self.height - 1, int(math.ceil(max(ay, by, cy))))
        if min_x > max_x or min_y > max_y:
            return

        red, green, blue = (
            max(0, min(255, int(channel)))
            for channel in color
        )
        framebuffer = self.framebuffer
        depth_buffer = self.depth_buffer
        area_sign = 1.0 if area > 0 else -1.0
        inverse_area = 1.0 / abs(area)
        edge_a_dx = (by - cy) * area_sign
        edge_a_dy = (cx - bx) * area_sign
        edge_b_dx = (cy - ay) * area_sign
        edge_b_dy = (ax - cx) * area_sign
        edge_c_dx = (ay - by) * area_sign
        edge_c_dy = (bx - ax) * area_sign
        sample_x = min_x + 0.5
        sample_y = min_y + 0.5
        row_a = (
            (cx - bx) * (sample_y - by)
            - (cy - by) * (sample_x - bx)
        ) * area_sign
        row_b = (
            (ax - cx) * (sample_y - cy)
            - (ay - cy) * (sample_x - cx)
        ) * area_sign
        row_c = (
            (bx - ax) * (sample_y - ay)
            - (by - ay) * (sample_x - ax)
        ) * area_sign
        depth_row = (
            row_a * az + row_b * bz + row_c * cz
        ) * inverse_area
        depth_dx = (
            edge_a_dx * az + edge_b_dx * bz + edge_c_dx * cz
        ) * inverse_area
        depth_dy = (
            edge_a_dy * az + edge_b_dy * bz + edge_c_dy * cz
        ) * inverse_area
        row_depth = (depth_row + 1.0) * 0.5
        depth_step_x = depth_dx * 0.5
        depth_step_y = depth_dy * 0.5

        for y in range(min_y, max_y + 1):
            weight_a = row_a
            weight_b = row_b
            weight_c = row_c
            depth = row_depth
            pixel_index = y * self.width + min_x
            for _x in range(min_x, max_x + 1):
                if weight_a >= 0.0 and weight_b >= 0.0 and weight_c >= 0.0:
                    if 0.0 <= depth < depth_buffer[pixel_index]:
                        depth_buffer[pixel_index] = depth
                        color_index = pixel_index * 3
                        framebuffer[color_index] = red
                        framebuffer[color_index + 1] = green
                        framebuffer[color_index + 2] = blue
                weight_a += edge_a_dx
                weight_b += edge_b_dx
                weight_c += edge_c_dx
                depth += depth_step_x
                pixel_index += 1
            row_a += edge_a_dy
            row_b += edge_b_dy
            row_c += edge_c_dy
            row_depth += depth_step_y

    @staticmethod
    def _clip_camera_polygon(vertices):
        planes = (
            (1.0, 0.0, 0.0, 1.0, 0.0),
            (-1.0, 0.0, 0.0, 1.0, 0.0),
            (0.0, 1.0, 0.0, 1.0, 0.0),
            (0.0, -1.0, 0.0, 1.0, 0.0),
            (0.0, 0.0, 1.0, 1.0, 0.0),
            (0.0, 0.0, -1.0, 1.0, 0.0),
            (0.0, 0.0, 0.0, 1.0, -1e-8),
        )
        polygon = list(vertices)
        for plane_x, plane_y, plane_z, plane_w, offset in planes:
            if not polygon:
                break

            clipped = []
            previous = polygon[-1]
            previous_distance = (
                plane_x * previous[0] + plane_y * previous[1]
                + plane_z * previous[2] + plane_w * previous[3] + offset
            )
            for current in polygon:
                current_distance = (
                    plane_x * current[0] + plane_y * current[1]
                    + plane_z * current[2] + plane_w * current[3] + offset
                )
                previous_inside = previous_distance >= 0.0
                current_inside = current_distance >= 0.0
                if previous_inside != current_inside:
                    amount = previous_distance / (
                        previous_distance - current_distance
                    )
                    clipped.append(tuple(
                        previous[index]
                        + amount * (current[index] - previous[index])
                        for index in range(4)
                    ))
                if current_inside:
                    clipped.append(current)
                previous = current
                previous_distance = current_distance
            polygon = clipped
        return polygon

    @staticmethod
    def _polygon_outside_clip(vertices):
        return (
            all(vertex[0] < -vertex[3] for vertex in vertices)
            or all(vertex[0] > vertex[3] for vertex in vertices)
            or all(vertex[1] < -vertex[3] for vertex in vertices)
            or all(vertex[1] > vertex[3] for vertex in vertices)
            or all(vertex[2] < -vertex[3] for vertex in vertices)
            or all(vertex[2] > vertex[3] for vertex in vertices)
            or all(vertex[3] <= 1e-8 for vertex in vertices)
        )

    @staticmethod
    def _clip_camera_line(point_a, point_b):
        start = list(point_a)
        end = list(point_b)
        planes = (
            lambda p: p[0] + p[3],
            lambda p: p[3] - p[0],
            lambda p: p[1] + p[3],
            lambda p: p[3] - p[1],
            lambda p: p[2] + p[3],
            lambda p: p[3] - p[2],
            lambda p: p[3] - 1e-8,
        )

        for plane in planes:
            start_distance = plane(start)
            end_distance = plane(end)
            if start_distance < 0.0 and end_distance < 0.0:
                return None
            if (start_distance < 0.0) != (end_distance < 0.0):
                amount = start_distance / (start_distance - end_distance)
                intersection = [
                    start[i] + amount * (end[i] - start[i]) for i in range(4)
                ]
                if start_distance < 0.0:
                    start = intersection
                else:
                    end = intersection
        return start, end

    def flush(self, view_projection_matrix):
        for mesh, model_matrix, color in self.batch_queue:
            model_view_projection = view_projection_matrix.multiply(model_matrix)
            clip_vertices = [
                model_view_projection.transform_vec4(vertex)
                for vertex in mesh.vertices
            ]

            if mesh.faces:
                for face, face_color in zip(mesh.faces, mesh.face_colors):
                    if mesh.cull_backfaces:
                        face_clip_vertices = [
                            clip_vertices[index] for index in face
                        ]
                        if all(vertex[3] > 1e-8 for vertex in face_clip_vertices):
                            ndc = [
                                (vertex[0] / vertex[3], vertex[1] / vertex[3])
                                for vertex in face_clip_vertices
                            ]
                            ndc_area = (
                                (ndc[1][0] - ndc[0][0])
                                * (ndc[2][1] - ndc[0][1])
                                - (ndc[1][1] - ndc[0][1])
                                * (ndc[2][0] - ndc[0][0])
                            )
                            if ndc_area <= 0.0:
                                continue
                    else:
                        face_clip_vertices = [
                            clip_vertices[index] for index in face
                        ]
                    if self._polygon_outside_clip(face_clip_vertices):
                        continue
                    polygon = self._clip_camera_polygon(
                        face_clip_vertices
                    )
                    if len(polygon) < 3:
                        continue
                    projected = []
                    for x, y, z, w in polygon:
                        projected.append((
                            (x / w + 1.0) * self.half_w,
                            (1.0 - y / w) * self.half_h,
                            z / w,
                        ))
                    for index in range(1, len(projected) - 1):
                        self._rasterize_triangle(
                            projected[0],
                            projected[index],
                            projected[index + 1],
                            face_color,
                            mesh.cull_backfaces,
                        )
            else:
                for index_a, index_b in mesh.edges:
                    clipped = self._clip_camera_line(
                        clip_vertices[index_a], clip_vertices[index_b]
                    )
                    if clipped is None:
                        continue
                    point_a, point_b = clipped
                    screen_points = []
                    for x, y, _z, w in (point_a, point_b):
                        ndc_x = x / w
                        ndc_y = y / w
                        screen_points.append((
                            (ndc_x + 1.0) * self.half_w,
                            (1.0 - ndc_y) * self.half_h,
                        ))
                    self.draw_line(
                        screen_points[0][0],
                        screen_points[0][1],
                        screen_points[1][0],
                        screen_points[1][1],
                        color,
                    )
        self.batch_queue.clear()


class PygameRenderCore(RenderCore):
    """Triangle renderer using Pygame's native polygon rasterizer."""

    def __init__(self, width, height):
        import pygame

        super().__init__(width, height)
        self._pygame = pygame
        self.surface = pygame.Surface((self.width, self.height), depth=24)

    def clear(self, r=0, g=0, b=0):
        self.surface.fill((
            max(0, min(255, int(r))),
            max(0, min(255, int(g))),
            max(0, min(255, int(b))),
        ))

    def flush(self, view_projection_matrix):
        triangles = []
        lines = []
        pygame = self._pygame
        for mesh, model_matrix, color in self.batch_queue:
            model_view_projection = view_projection_matrix.multiply(model_matrix)
            clip_vertices = [
                model_view_projection.transform_vec4(vertex)
                for vertex in mesh.vertices
            ]
            if mesh.faces:
                for face, face_color in zip(mesh.faces, mesh.face_colors):
                    face_vertices = [clip_vertices[index] for index in face]
                    if self._polygon_outside_clip(face_vertices):
                        continue
                    if mesh.cull_backfaces and all(
                        vertex[3] > 1e-8 for vertex in face_vertices
                    ):
                        ndc = [
                            (vertex[0] / vertex[3], vertex[1] / vertex[3])
                            for vertex in face_vertices
                        ]
                        ndc_area = (
                            (ndc[1][0] - ndc[0][0])
                            * (ndc[2][1] - ndc[0][1])
                            - (ndc[1][1] - ndc[0][1])
                            * (ndc[2][0] - ndc[0][0])
                        )
                        if ndc_area <= 0.0:
                            continue

                    polygon = self._clip_camera_polygon(face_vertices)
                    if len(polygon) < 3:
                        continue
                    projected = [
                        (
                            (x / w + 1.0) * self.half_w,
                            (1.0 - y / w) * self.half_h,
                            z / w,
                        )
                        for x, y, z, w in polygon
                    ]
                    for index in range(1, len(projected) - 1):
                        points = (
                            projected[0],
                            projected[index],
                            projected[index + 1],
                        )
                        triangles.append((
                            sum(point[2] for point in points) / 3.0,
                            face_color,
                            tuple(
                                (round(point[0]), round(point[1]))
                                for point in points
                            ),
                        ))
            else:
                for index_a, index_b in mesh.edges:
                    clipped = self._clip_camera_line(
                        clip_vertices[index_a],
                        clip_vertices[index_b],
                    )
                    if clipped is None:
                        continue
                    projected = [
                        (
                            (x / w + 1.0) * self.half_w,
                            (1.0 - y / w) * self.half_h,
                            z / w,
                        )
                        for x, y, z, w in clipped
                    ]
                    lines.append((
                        (projected[0][2] + projected[1][2]) * 0.5,
                        color,
                        tuple(
                            (round(point[0]), round(point[1]))
                            for point in projected
                        ),
                    ))

        for _depth, color, points in sorted(
            triangles,
            key=lambda triangle: triangle[0],
            reverse=True,
        ):
            pygame.draw.polygon(self.surface, color, points)
        for _depth, color, points in sorted(
            lines,
            key=lambda line: line[0],
            reverse=True,
        ):
            pygame.draw.line(self.surface, color, points[0], points[1])
        self.batch_queue.clear()


def create_cube_mesh(size=1.0):
    if size <= 0.0:
        raise ValueError("El tamaño del cubo debe ser positivo")
    half_size = size * 0.5
    vertices = [
        Vec3(-half_size, -half_size, -half_size),
        Vec3(half_size, -half_size, -half_size),
        Vec3(half_size, half_size, -half_size),
        Vec3(-half_size, half_size, -half_size),
        Vec3(-half_size, -half_size, half_size),
        Vec3(half_size, -half_size, half_size),
        Vec3(half_size, half_size, half_size),
        Vec3(-half_size, half_size, half_size),
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    return Mesh(vertices, edges)


def create_box_mesh(width, height, depth, color):
    if min(width, height, depth) <= 0.0:
        raise ValueError("Las dimensiones de la caja deben ser positivas")
    half_x, half_y, half_z = width * 0.5, height * 0.5, depth * 0.5
    vertices = [
        Vec3(-half_x, -half_y, -half_z),
        Vec3(half_x, -half_y, -half_z),
        Vec3(half_x, half_y, -half_z),
        Vec3(-half_x, half_y, -half_z),
        Vec3(-half_x, -half_y, half_z),
        Vec3(half_x, -half_y, half_z),
        Vec3(half_x, half_y, half_z),
        Vec3(-half_x, half_y, half_z),
    ]
    face_definitions = (
        ((0, 4, 7, 3), 0.78),
        ((5, 1, 2, 6), 0.85),
        ((4, 0, 1, 5), 0.55),
        ((3, 7, 6, 2), 1.15),
        ((1, 0, 3, 2), 0.7),
        ((4, 5, 6, 7), 1.0),
    )
    faces = []
    face_colors = []
    for indices, shade in face_definitions:
        triangle_color = tuple(min(255, int(channel * shade)) for channel in color)
        faces.extend((
            (indices[0], indices[1], indices[2]),
            (indices[0], indices[2], indices[3]),
        ))
        face_colors.extend((triangle_color, triangle_color))
    return Mesh(vertices, [], faces, face_colors, cull_backfaces=True)


def create_ellipsoid_mesh(radius_x, radius_y, radius_z, color, segments=8, rings=5):
    if min(radius_x, radius_y, radius_z) <= 0.0:
        raise ValueError("Los radios de la elipsoide deben ser positivos")
    if segments < 3 or rings < 2:
        raise ValueError("La elipsoide requiere al menos 3 segmentos y 2 anillos")

    vertices = []
    for ring in range(rings + 1):
        latitude = math.pi * ring / rings
        sin_latitude = math.sin(latitude)
        cos_latitude = math.cos(latitude)
        for segment in range(segments):
            longitude = 2.0 * math.pi * segment / segments
            vertices.append(Vec3(
                radius_x * sin_latitude * math.cos(longitude),
                radius_y * cos_latitude,
                radius_z * sin_latitude * math.sin(longitude),
            ))

    faces = []
    face_colors = []
    for ring in range(rings):
        for segment in range(segments):
            next_segment = (segment + 1) % segments
            top_left = ring * segments + segment
            top_right = ring * segments + next_segment
            bottom_left = (ring + 1) * segments + segment
            bottom_right = (ring + 1) * segments + next_segment
            faces.extend((
                (top_left, bottom_left, top_right),
                (top_right, bottom_left, bottom_right),
            ))
            shade = 0.82 + 0.18 * math.cos(2.0 * math.pi * segment / segments)
            shaded_color = tuple(min(255, int(channel * shade)) for channel in color)
            face_colors.extend((shaded_color, shaded_color))

    return Mesh(vertices, [], faces, face_colors, cull_backfaces=True)


def create_voxel_terrain(width=12, depth=12):
    """Crea una pequeña elevación de bloques como una malla sólida."""
    if width <= 0 or depth <= 0:
        raise ValueError("El terreno debe tener ancho y profundidad positivos")

    blocks = set()
    for x in range(width):
        for z in range(depth):
            height = 1 + int(
                (math.sin(x * 0.47) + math.cos(z * 0.39) + 2.2) * 0.45
            )
            for y in range(height):
                blocks.add((x, y, z))
    return VoxelTerrainMesh(width, depth, blocks)
