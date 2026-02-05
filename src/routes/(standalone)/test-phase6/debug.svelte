<script lang="ts">
	/**
	 * Minimal debug test - bypasses custom Canvas wrapper
	 * to verify basic Threlte rendering works.
	 */
	import { Canvas } from '@threlte/core';
	import { T } from '@threlte/core';
</script>

<div class="container">
	<h1>Minimal Threlte Test</h1>
	<p>If you see colored cubes below, Threlte is working.</p>

	<div class="canvas-box">
		<Canvas>
			<!-- Camera looking at origin -->
			<T.PerspectiveCamera
				makeDefault
				position={[5, 5, 5]}
				fov={60}
				oncreate={(ref) => ref.lookAt(0, 0, 0)}
			/>

			<!-- Lights -->
			<T.AmbientLight intensity={0.5} />
			<T.DirectionalLight position={[10, 10, 10]} intensity={1} />

			<!-- Red cube at origin -->
			<T.Mesh position={[0, 0, 0]}>
				<T.BoxGeometry args={[1, 1, 1]} />
				<T.MeshStandardMaterial color="red" />
			</T.Mesh>

			<!-- Green cube -->
			<T.Mesh position={[2, 0, 0]}>
				<T.BoxGeometry args={[0.5, 0.5, 0.5]} />
				<T.MeshStandardMaterial color="green" />
			</T.Mesh>

			<!-- Blue cube -->
			<T.Mesh position={[0, 0, 2]}>
				<T.BoxGeometry args={[0.5, 0.5, 0.5]} />
				<T.MeshStandardMaterial color="blue" />
			</T.Mesh>
		</Canvas>
	</div>
</div>

<style>
	.container {
		width: 100%;
		height: 100vh;
		background: #1a1a2e;
		color: white;
		font-family: system-ui, sans-serif;
		padding: 20px;
		box-sizing: border-box;
	}

	h1 {
		margin: 0 0 10px 0;
		color: #00ff88;
	}

	p {
		margin: 0 0 20px 0;
		color: #888;
	}

	.canvas-box {
		width: 100%;
		height: calc(100vh - 100px);
		background: #000;
		border: 2px solid #333;
		border-radius: 8px;
		overflow: hidden;
	}
</style>
